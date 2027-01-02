#!/usr/bin/env python3
"""Offline dependency-only HPC workflow duration and deadline screen (MIT)."""
import argparse
import collections
import heapq
import json
import re
import sys

LIMIT = 262144
MAX_TASKS = 1024
MAX_EDGES = 8192
MAX_TIME = 2**53 - 1
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def fields(obj, expected):
    if type(obj) is not dict or set(obj) != set(expected):
        raise ValueError("unexpected or missing fields")


def number(x, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError("invalid integer duration or deadline")
    return x


def ident(x):
    if type(x) is not str or not IDENT.fullmatch(x):
        raise ValueError("invalid identifier")
    return x


def audit(data):
    fields(data, ("revision", "deadline_ms", "tasks"))
    revision = ident(data["revision"])
    deadline = number(data["deadline_ms"], 1, MAX_TIME)
    items = data["tasks"]
    if type(items) is not list or not 1 <= len(items) <= MAX_TASKS:
        raise ValueError("invalid task count")
    durations, predecessors = {}, {}
    edges = 0
    for item in items:
        fields(item, ("id", "duration_ms", "after"))
        name = ident(item["id"])
        if name in durations:
            raise ValueError("duplicate task id")
        durations[name] = number(item["duration_ms"], 1, MAX_TIME)
        after = item["after"]
        if type(after) is not list:
            raise ValueError("after must be a list")
        edges += len(after)
        if edges > MAX_EDGES:
            raise ValueError("too many edges")
        deps = [ident(x) for x in after]
        if len(set(deps)) != len(deps) or name in deps:
            raise ValueError("duplicate dependency or self-edge")
        predecessors[name] = sorted(deps)
    if sum(durations.values()) > MAX_TIME:
        raise ValueError("duration sum exceeds supported exact range")
    successors = collections.defaultdict(list)
    indegree = {}
    for name, deps in predecessors.items():
        indegree[name] = len(deps)
        for dep in deps:
            if dep not in durations:
                raise ValueError("unknown dependency")
            successors[dep].append(name)
    ready = [name for name in durations if indegree[name] == 0]
    heapq.heapify(ready)
    order, start, finish, parent = [], {}, {}, {}
    while ready:
        name = heapq.heappop(ready)
        order.append(name)
        deps = predecessors[name]
        parent[name] = min(deps, key=lambda x: (-finish[x], x)) if deps else None
        start[name] = finish[parent[name]] if deps else 0
        finish[name] = start[name] + durations[name]
        for nxt in successors[name]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                heapq.heappush(ready, nxt)
    if len(order) != len(durations):
        raise ValueError("dependency cycle")
    end = min(order, key=lambda x: (-finish[x], x))
    makespan = finish[end]
    path = []
    while end is not None:
        path.append(end)
        end = parent[end]
    # Latest finishes relative to the dependency-only optimum, not the external deadline.
    latest = {}
    for name in reversed(order):
        latest[name] = min((latest[s] - durations[s] for s in successors[name]),
                           default=makespan)
    return {
        "revision": revision,
        "status": "hold" if makespan > deadline else "eligible_for_review",
        "dependency_only_makespan_ms": makespan,
        "sum_task_duration_ms": sum(durations.values()),
        "deadline_ms": deadline,
        "deadline_margin_ms": deadline - makespan,
        "one_critical_path": list(reversed(path)),
        "tasks": [
            {"id": n, "earliest_start_ms": start[n], "earliest_finish_ms": finish[n],
             "total_float_ms": latest[n] - finish[n]}
            for n in sorted(order)
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args = parser.parse_args()
    try:
        with open(args.manifest, "rb") as f:
            raw = f.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("manifest exceeds byte limit")
        result = audit(json.loads(raw.decode("utf-8"), object_pairs_hook=unique))
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        print("Invalid manifest: " + str(error), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return int(result["status"] == "hold")


if __name__ == "__main__":
    sys.exit(main())
