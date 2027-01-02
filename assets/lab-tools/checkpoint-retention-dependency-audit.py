#!/usr/bin/env python3
"""Audit a declared checkpoint retention dependency graph, offline. MIT."""
import argparse
from collections import deque
import json
from pathlib import Path
import re
import sys

MAX_BYTES = 2 * 1024 * 1024
MAX_OBJECTS = 4096
MAX_EDGES = 65536
MAX_ROOTS = 128
STATES = {"verified", "unverified", "absent"}
ID = re.compile(r"[A-Za-z0-9_-]{1,48}\Z")

def unique_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k] = v
    return out

def ident(x):
    if not isinstance(x, str) or not ID.fullmatch(x):
        raise ValueError("invalid identifier")
    return x

def ids(x, limit):
    if not isinstance(x, list) or len(x) > limit:
        raise ValueError("expected a bounded identifier list")
    result = [ident(v) for v in x]
    if len(set(result)) != len(result):
        raise ValueError("duplicate identifier in list")
    return result

def analyze(data):
    if not isinstance(data, dict) or set(data) != {"objects", "keep", "proposed_retire"}:
        raise ValueError("expected objects, keep, proposed_retire")
    objects = data["objects"]
    if not isinstance(objects, list) or not 1 <= len(objects) <= MAX_OBJECTS:
        raise ValueError("invalid object count")
    by_id = {}
    edge_count = 0
    for obj in objects:
        if not isinstance(obj, dict) or set(obj) != {"id","bytes","state","requires"}:
            raise ValueError("invalid object fields")
        key = ident(obj["id"])
        if key in by_id:
            raise ValueError("duplicate object")
        if type(obj["bytes"]) is not int or not 0 <= obj["bytes"] <= 10**18:
            raise ValueError("invalid declared byte count")
        if not isinstance(obj["state"], str) or obj["state"] not in STATES:
            raise ValueError("invalid evidence state")
        deps = ids(obj["requires"], MAX_OBJECTS)
        edge_count += len(deps)
        if edge_count > MAX_EDGES:
            raise ValueError("too many edges")
        by_id[key] = (obj["bytes"], obj["state"], deps)
    roots = ids(data["keep"], MAX_ROOTS)
    retire = set(ids(data["proposed_retire"], MAX_OBJECTS))
    if not roots:
        raise ValueError("at least one protected recovery root is required")
    if not (set(roots) | retire) <= by_id.keys():
        raise ValueError("unknown root or retirement ID")
    # Require a complete, acyclic declared graph (including unprotected objects).
    degree = {k: len(v[2]) for k, v in by_id.items()}
    dependents = {k: [] for k in by_id}
    for key, (_, _, deps) in by_id.items():
        for dep in deps:
            if dep not in by_id:
                raise ValueError("unknown dependency; represent absent items explicitly")
            dependents[dep].append(key)
    q = deque(k for k, d in degree.items() if d == 0)
    seen = 0
    while q:
        key = q.popleft()
        seen += 1
        for child in dependents[key]:
            degree[child] -= 1
            if degree[child] == 0:
                q.append(child)
    if seen != len(by_id):
        raise ValueError("dependency cycle")
    def closure(root):
        reached, todo = set(), [root]
        while todo:
            key = todo.pop()
            if key in reached:
                continue
            reached.add(key)
            todo.extend(by_id[key][2])
        return reached
    required = set()
    root_rows = {}
    for root in sorted(roots):
        needed = closure(root)
        required.update(needed)
        absent = sorted(k for k in needed if by_id[k][1] == "absent")
        unverified = sorted(k for k in needed if by_id[k][1] == "unverified")
        overlap = sorted(needed & retire)
        root_rows[root] = {"required_objects": sorted(needed), "absent": absent,
                           "unverified": unverified, "proposed_retire_conflicts": overlap,
                           "declared_ready": not (absent or unverified or overlap)}
    outside = retire - required
    result = {"status": "eligible-for-review" if all(r["declared_ready"] for r in root_rows.values()) else "hold",
              "object_count": len(by_id), "dependency_count": edge_count,
              "roots": root_rows,
              "protected_objects": sorted(required),
              "protected_declared_bytes": sum(by_id[k][0] for k in required),
              "retire_conflicts": sorted(retire & required),
              "retire_outside_protected_closure": sorted(outside),
              "retire_outside_not_declared_absent_bytes": sum(by_id[k][0] for k in outside if by_id[k][1] != "absent")}
    return result

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory", type=Path, help="small operator-reviewed JSON inventory")
    args = p.parse_args(argv)
    try:
        with args.inventory.open("rb") as f:
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("inventory too large")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
        result = analyze(data)
    except (OSError, UnicodeError, ValueError, RecursionError) as e:
        print("invalid inventory: " + str(e), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "eligible-for-review" else 1

if __name__ == "__main__":
    sys.exit(main())
