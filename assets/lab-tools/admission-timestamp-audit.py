#!/usr/bin/env python3
"""Offline fixed-cohort admission accounting. MIT; see LICENSE.txt."""
import argparse
import json
import re
import sys
from pathlib import Path

MAX_ROWS = 100000
MAX_BYTES = 32 * 1024 * 1024
CLOCKS = ("release", "submit", "eligible", "start", "end", "decision")
OUTCOMES = ("accepted", "rejected", "pending", "missing")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def keys(obj, expected):
    check(isinstance(obj, dict) and set(obj) == set(expected),
          f"invalid object keys; expected {', '.join(expected)}")


def ident(s):
    check(isinstance(s, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", s),
          "invalid identifier")
    return s


def timestamp(x):
    check(type(x) is int and 0 <= x <= 10**12, "invalid integer UTC seconds")
    return x


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def distribution(series):
    ordered = sorted(series)
    n = len(ordered)
    return {"n": n, "p50_seconds": ordered[(50*n+99)//100-1] if n else None,
            "p95_seconds": ordered[(95*n+99)//100-1] if n else None,
            "max_seconds": ordered[-1] if n else None}


def audit(data):
    keys(data, ("cutoff", "required", "cohorts"))
    cutoff = timestamp(data["cutoff"])
    required = data["required"]
    check(isinstance(required, list) and 1 <= len(required) <= MAX_ROWS,
          "required list outside bounds")
    ids = set(map(ident, required))
    check(len(ids) == len(required), "duplicate required ID")
    cohorts = data["cohorts"]
    check(isinstance(cohorts, list) and 1 <= len(cohorts) <= 100,
          "cohort list outside bounds")
    check(len(ids)*len(cohorts) <= MAX_ROWS, "too many total required rows")
    report = {"cutoff": cutoff, "cohorts": []}
    seen_cohorts = set()
    releases = {}
    for cohort in cohorts:
        keys(cohort, ("id", "records"))
        label = ident(cohort["id"])
        check(label not in seen_cohorts, "duplicate cohort ID")
        seen_cohorts.add(label)
        rows = cohort["records"]
        check(isinstance(rows, list) and len(rows) <= len(ids), "invalid record count")
        seen = set()
        counts = dict.fromkeys(OUTCOMES, 0)
        durations = {k: [] for k in ("before_submission", "submitted_not_eligible",
                     "eligible_to_start", "execution_wall", "end_to_decision",
                     "accepted_release_to_decision", "pending_age")}
        for row in rows:
            keys(row, ("id", "outcome", *CLOCKS))
            rid = ident(row["id"])
            check(rid in ids and rid not in seen, "unknown or duplicate case record")
            seen.add(rid)
            status = row["outcome"]
            check(status in OUTCOMES[:3], "invalid explicit outcome")
            clock = [row[k] for k in CLOCKS]
            # The first five clocks form a prefix: no guessed intermediate events.
            check(clock[0] is not None, "release required")
            rel = timestamp(clock[0])
            check(rid not in releases or releases[rid] == rel, "case release differs across cohorts")
            releases[rid] = rel
            prefix = clock[:5]
            last = -1
            gap = False
            for stamp in prefix:
                if stamp is None:
                    gap = True
                else:
                    ts = timestamp(stamp)
                    check(not gap and last <= ts <= cutoff, "missing or non-monotonic clock")
                    last = ts
            decision = clock[-1]
            if status == "pending":
                check(decision is None, "pending must have no decision")
                durations["pending_age"].append(cutoff-clock[0])
            else:
                d = timestamp(decision)
                check(last <= d <= cutoff, "decision outside observation window")
                if status == "accepted":
                    check(clock[4] is not None, "accepted result requires execution end")
                    durations["accepted_release_to_decision"].append(d-clock[0])
                elif clock[3] is not None:
                    check(clock[4] is not None, "started rejected job requires end")
            counts[status] += 1
            for index, metric in enumerate(("before_submission", "submitted_not_eligible",
                                            "eligible_to_start", "execution_wall")):
                a, b = clock[index:index+2]
                if b is not None:
                    durations[metric].append(b-a)
            if clock[4] is not None and decision is not None:
                durations["end_to_decision"].append(decision-clock[4])
        counts["missing"] = len(ids)-len(seen)
        report["cohorts"].append({"id": label, "required": len(ids), "outcomes": counts,
                                  "intervals": {k: distribution(v) for k,v in durations.items()},
                                  "complete_accepted": counts["accepted"] == len(ids)})
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    args = p.parse_args()
    try:
        with args.input.open("rb") as source:
            contents = source.read(MAX_BYTES+1)
        check(len(contents) <= MAX_BYTES, "input too large")
        report = audit(json.loads(contents, object_pairs_hook=unique_object))
    except (OSError, UnicodeError, ValueError, TypeError, RecursionError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if all(c["complete_accepted"] for c in report["cohorts"]) else 1


if __name__ == "__main__":
    sys.exit(main())
