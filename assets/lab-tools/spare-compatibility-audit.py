#!/usr/bin/env python3
"""Offline, one-to-one spare assignment bounds for declared HPC service cases."""
import argparse
import json
import re
import sys
from pathlib import Path

ID = re.compile(r"[A-Za-z0-9_-]{1,48}\Z")
STATES = {"yes", "no", "unknown"}
LIMIT = 128

def exact_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("invalid object fields")
    return obj

def ident(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("invalid identifier")
    return value

def roster(value, limit=LIMIT):
    if not isinstance(value, list) or not 1 <= len(value) <= limit:
        raise ValueError("invalid roster size")
    result = [ident(x) for x in value]
    if len(set(result)) != len(result):
        raise ValueError("duplicate identifier")
    return sorted(result)

def state(value):
    if not isinstance(value, str) or value not in STATES:
        raise ValueError("invalid evidence state")
    return value

def unique_pairs(items, keys, keyfn, valfn, max_len):
    if not isinstance(items, list) or len(items) > max_len:
        raise ValueError("invalid observation list")
    result = {}
    for row in items:
        exact_keys(row, keys)
        key = keyfn(row)
        if key in result:
            raise ValueError("duplicate observation")
        result[key] = valfn(row)
    return result

def matching(left, graph):
    """Augment along alternating paths, sorted for reproducible witnesses."""
    assigned = {}  # spare -> demand
    def augment(demand, seen):
        for spare in graph[demand]:
            if spare in seen:
                continue
            seen.add(spare)
            if spare not in assigned or augment(assigned[spare], seen):
                assigned[spare] = demand
                return True
        return False
    for demand in left:
        augment(demand, set())
    return dict(sorted((d, s) for s, d in assigned.items()))

def deficit(left, graph, match):
    """If max matching incomplete, return a Hall deficiency witness."""
    inverse = {s: d for d, s in match.items()}
    reach = set(left) - set(match)
    queue = sorted(reach)
    neighbors = set()
    for d in queue:
        for s in graph[d]:
            if s in neighbors:
                continue
            neighbors.add(s)
            assert s in inverse, "augmenting path contradicts maximum"
            v = inverse[s]
            if v not in reach:
                reach.add(v)
                queue.append(v)
    assert len(neighbors) < len(reach)
    return {"demands": sorted(reach), "possible_spares": sorted(neighbors),
            "shortfall": len(reach) - len(neighbors)}

def audit(data):
    exact_keys(data, ("expected_spares", "expected_demands", "availability", "eligibility", "scenarios"))
    spares = roster(data["expected_spares"])
    demands = roster(data["expected_demands"])
    av = unique_pairs(data["availability"], ("spare", "state"),
                      lambda r: ident(r["spare"]), lambda r: state(r["state"]), LIMIT)
    el = unique_pairs(data["eligibility"], ("demand", "spare", "state"),
                      lambda r: (ident(r["demand"]), ident(r["spare"])),
                      lambda r: state(r["state"]), LIMIT * LIMIT)
    if set(av) - set(spares) or any(d not in demands or s not in spares for d, s in el):
        raise ValueError("observation outside declared rosters")
    scenarios = unique_pairs(data["scenarios"], ("id", "demands"),
                             lambda r: ident(r["id"]), lambda r: roster(r["demands"]), 64)
    if not scenarios or set().union(*(set(v) for v in scenarios.values())) != set(demands):
        raise ValueError("scenario coverage must equal demand roster")
    results = {}
    for scene, left in sorted(scenarios.items()):
        lo, hi = {}, {}
        for d in left:
            lo[d] = [s for s in spares if av.get(s) == "yes" and el.get((d,s)) == "yes"]
            hi[d] = [s for s in spares if av.get(s) != "no" and el.get((d,s)) != "no"]
        certain, possible = matching(left,lo), matching(left,hi)
        assert len(certain) <= len(possible) <= len(left)
        status = "pass" if len(certain) == len(left) else ("fail" if len(possible) < len(left) else "indeterminate")
        row = {"decision":status, "demand_count":len(left),
               "confirmed_count":len(certain), "possible_count":len(possible),
               "confirmed_assignment":certain, "possible_assignment":possible}
        if status == "fail":
            row["deficit_witness"] = deficit(left,hi,possible)
        if status == "indeterminate":
            row["unresolved_witness_edges"] = [
                {"demand":d,"spare":s,"availability":av.get(s,"unknown"),
                 "eligibility":el.get((d,s),"unknown")} for d,s in possible.items()
                 if s not in lo[d]]
        results[scene] = row
    decisions = {row["decision"] for row in results.values()}
    overall = "fail" if "fail" in decisions else ("indeterminate" if "indeterminate" in decisions else "pass")
    return {"decision":overall, "scenarios":results}

def reject_duplicate_keys(pairs):
    obj = {}
    for k,v in pairs:
        if k in obj:
            raise ValueError("duplicate JSON key")
        obj[k] = v
    return obj

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        with args.manifest.open("rb") as f:
            raw = f.read(1024*1024+1)
        if len(raw)>1024*1024:
            raise ValueError("manifest exceeds 1 MiB")
        data=json.loads(raw,object_pairs_hook=reject_duplicate_keys)
        result=audit(data)
    except (OSError,ValueError,UnicodeError,RecursionError) as e:
        print(f"Invalid manifest: {e}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0 if result["decision"]=="pass" else 1

if __name__ == "__main__":
    sys.exit(main())
