#!/usr/bin/env python3
"""Offline exact/bounded whole-node placement witness for disjoint eligible pools."""
import argparse
import json
import re
import sys
from pathlib import Path

MAX_BYTES = 1048576
MAX_STATES = 500000

class SearchLimit(Exception):
    pass

def check(condition, message):
    if not condition:
        raise ValueError(message)

def identifier(v):
    return isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,48}", v)

def integer(v, low, high):
    return type(v) is int and low <= v <= high

def object_keys(v, expected):
    return isinstance(v, dict) and set(v) == set(expected)

def no_duplicate_keys(pairs):
    result = {}
    for k, v in pairs:
        check(k not in result, f"duplicate JSON key: {k}")
        result[k] = v
    return result

def solve(data, limit=100000):
    check(integer(limit, 1, MAX_STATES), "invalid search-state limit")
    check(object_keys(data, ("pools", "jobs")), "expected pools and jobs")
    pools, jobs = data["pools"], data["jobs"]
    check(isinstance(pools, list) and 1 <= len(pools) <= 12, "1..12 pools required")
    check(isinstance(jobs, list) and 1 <= len(jobs) <= 24, "1..24 jobs required")
    capacity = {}
    for p in pools:
        check(object_keys(p, ("id", "nodes")), "pool needs id and nodes")
        check(identifier(p["id"]) and p["id"] not in capacity, "invalid or duplicate pool id")
        check(integer(p["nodes"], 0, 100000), "pool nodes must be an integer 0..100000")
        capacity[p["id"]] = p["nodes"]
    pool_ids = sorted(capacity)
    index = {p: i for i, p in enumerate(pool_ids)}
    initial = tuple(capacity[p] for p in pool_ids)
    specs = []
    seen = set()
    for j in jobs:
        check(object_keys(j, ("id", "nodes", "eligible_pools")), "job needs id, nodes, eligible_pools")
        jid, nodes, eligible = j["id"], j["nodes"], j["eligible_pools"]
        check(identifier(jid) and jid not in seen, "invalid or duplicate job id")
        seen.add(jid)
        check(integer(nodes, 1, 100000), "job nodes must be a positive integer <=100000")
        check(isinstance(eligible, list) and eligible, "job needs eligible pools")
        check(all(identifier(p) and p in capacity for p in eligible), "unknown/invalid eligible pool")
        check(len(set(eligible)) == len(eligible), "duplicate eligible pool")
        allowed = tuple(sorted(index[p] for p in eligible))
        specs.append((jid, nodes, allowed))
    specs.sort(key=lambda j: (len(j[2]), -j[1], j[0]))
    suffix = [0] * (len(specs) + 1)
    for i in range(len(specs) - 1, -1, -1):
        suffix[i] = suffix[i+1] + specs[i][1]
    dead = set()
    explored = 0
    def search(i, remaining):
        nonlocal explored
        if i == len(specs):
            return ()
        state = (i, remaining)
        if state in dead:
            return None
        if explored == limit:
            raise SearchLimit()
        explored += 1
        # Necessary conditions only; they cannot rule out a valid witness.
        if suffix[i] > sum(remaining) or any(
            not any(remaining[k] >= n for k in allowed)
            for _, n, allowed in specs[i:]
        ):
            dead.add(state)
            return None
        jid, n, allowed = specs[i]
        choices = sorted((k for k in allowed if remaining[k] >= n),
                         key=lambda k: (remaining[k]-n, pool_ids[k]))
        for k in choices:
            after = list(remaining)
            after[k] -= n
            tail = search(i + 1, tuple(after))
            if tail is not None:
                return ((jid, pool_ids[k], n),) + tail
        dead.add(state)
        return None
    try:
        witness = search(0, initial)
    except SearchLimit:
        result = "undecided"
        witness = None
    else:
        result = "fits" if witness is not None else "infeasible"
    report = {"status": result, "states_explored": explored, "state_limit": limit,
              "total_eligible_nodes": sum(initial), "requested_nodes": suffix[0],
              "assignment": None, "remaining_by_pool": None}
    if witness is not None:
        remaining = capacity.copy()
        assignment = {}
        for jid, pid, n in witness:
            assignment[jid] = pid
            remaining[pid] -= n
        report["assignment"] = dict(sorted(assignment.items()))
        report["remaining_by_pool"] = dict(sorted(remaining.items()))
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--state-limit", type=int, default=100000)
    args = parser.parse_args()
    try:
        check(integer(args.state_limit, 1, MAX_STATES), "state limit must be 1..500000")
        with args.input.open("rb") as source:
            raw = source.read(MAX_BYTES+1)
        check(len(raw) <= MAX_BYTES, "input too large")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicate_keys)
        report = solve(data, args.state_limit)
    except (OSError, UnicodeError, ValueError, RecursionError) as e:
        print("input error:", e, file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return {"fits": 0, "infeasible": 1, "undecided": 3}[report["status"]]

if __name__ == "__main__":
    sys.exit(main())
