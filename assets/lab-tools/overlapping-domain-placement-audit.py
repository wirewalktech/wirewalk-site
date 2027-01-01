#!/usr/bin/env python3
"""Offline homogeneous-node placement screen with overlapping failure dependencies."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

MAX_NODES = 100_000
MAX_SCENARIOS = 500
MAX_FILE_BYTES = 16 * 1024 * 1024
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z")


def no_duplicate_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def keys(obj, expected, field):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise ValueError(f"{field} must contain exactly {', '.join(expected)}")


def label(value, field):
    if not isinstance(value, str) or not LABEL.fullmatch(value):
        raise ValueError(f"{field}: invalid label")
    return value


def positive(value, field):
    if type(value) is not int or not 1 <= value <= MAX_NODES:
        raise ValueError(f"{field}: integer from 1 through {MAX_NODES} required")
    return value


def labels(value, field, maximum=64):
    if not isinstance(value, list) or len(value) > maximum:
        raise ValueError(f"{field}: expected list of at most {maximum} labels")
    result = set(label(v, field) for v in value)
    if len(result) != len(value):
        raise ValueError(f"{field}: duplicate label")
    return result


def audit(document):
    keys(document, ("nodes_per_job", "required_groups", "nodes", "scenarios"), "document")
    width = positive(document["nodes_per_job"], "nodes_per_job")
    required = positive(document["required_groups"], "required_groups")
    nodes = document["nodes"]
    scenarios = document["scenarios"]
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= MAX_NODES:
        raise ValueError("nodes: nonempty bounded list required")
    if not isinstance(scenarios, list) or not 1 <= len(scenarios) <= MAX_SCENARIOS:
        raise ValueError("scenarios: nonempty bounded list required")
    seen_nodes, known, pools = set(), set(), set()
    eligible = []
    for i, entry in enumerate(nodes):
        field = f"node[{i}]"
        keys(entry, ("id", "pool", "eligible", "dependencies"), field)
        node_id = label(entry["id"], field + ".id")
        if node_id in seen_nodes:
            raise ValueError("node IDs must be unique")
        seen_nodes.add(node_id)
        pool = label(entry["pool"], field + ".pool")
        pools.add(pool)
        deps = labels(entry["dependencies"], field + ".dependencies")
        if not deps:
            raise ValueError("node dependencies must be explicitly listed")
        known.update(deps)
        if type(entry["eligible"]) is not bool:
            raise ValueError("eligible must be boolean")
        if entry["eligible"]:
            eligible.append((pool, deps))
    checks = [("normal", set())]
    seen_scenarios = {"normal"}
    for i, entry in enumerate(scenarios):
        keys(entry, ("id", "failed_dependencies"), f"scenario[{i}]")
        name = label(entry["id"], f"scenario[{i}].id")
        if name in seen_scenarios:
            raise ValueError("scenario ID reserved or duplicated")
        seen_scenarios.add(name)
        failed = labels(entry["failed_dependencies"], f"scenario[{i}].failed_dependencies")
        if not failed or not failed <= known:
            raise ValueError("scenario must refer to at least one known dependency")
        checks.append((name, failed))
    result = []
    for name, failed in checks:
        survivors = Counter(pool for pool, deps in eligible if not deps & failed)
        counts = {pool: survivors[pool] for pool in sorted(pools)}
        complete_groups = sum(n // width for n in counts.values())
        surviving = sum(counts.values())
        result.append({
            "scenario": name,
            "failed_dependencies": sorted(failed),
            "eligible_nodes": surviving,
            "unavailable_prequalified_nodes": len(eligible) - surviving,
            "survivors_by_pool": counts,
            "complete_groups": complete_groups,
            "largest_pool_nodes": max(counts.values(), default=0),
            "stranded_nodes": sum(n % width for n in counts.values()),
            "decision": "fits-model" if complete_groups >= required else "hold-model",
        })
    return {"nodes_per_job": width, "required_groups": required,
            "inventory_nodes": len(nodes), "prequalified_nodes": len(eligible),
            "scenarios": result,
            "decision": "fits-model" if all(r["decision"] == "fits-model" for r in result) else "hold-model"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as stream:
            data = stream.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ValueError("input file exceeds size limit")
        result = audit(json.loads(data.decode("utf-8"), object_pairs_hook=no_duplicate_keys))
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["decision"] == "fits-model" else 1


if __name__ == "__main__":
    sys.exit(main())
