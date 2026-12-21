#!/usr/bin/env python3
"""Audit a globally or per-rank ordered MPI request-lifecycle CSV.
Input: rank,request,event,time_ns; events: post,complete.
Request IDs can be reused only after completion. Times use each rank's clock.
"""
import argparse
import csv
import sys
from collections import defaultdict

def audit(stream, cap):
    active = defaultdict(dict)
    peaks = defaultdict(int)
    last = {}
    completed = defaultdict(int)
    max_age = defaultdict(int)
    for line, row in enumerate(csv.DictReader(stream), 2):
        try:
            rank = int(row["rank"])
            ts = int(row["time_ns"])
            key = row["request"].strip()
            event = row["event"]
            if rank < 0 or ts < 0 or not key or ts < last.get(rank, 0):
                raise ValueError("invalid rank, request or per-rank timestamp")
            last[rank] = ts
            if event == "post":
                if key in active[rank]:
                    raise ValueError("duplicate active request")
                active[rank][key] = ts
                peaks[rank] = max(peaks[rank], len(active[rank]))
            elif event == "complete":
                if key not in active[rank]:
                    raise ValueError("completion without a matching post")
                age = ts - active[rank].pop(key)
                max_age[rank] = max(max_age[rank], age)
                completed[rank] += 1
            else:
                raise ValueError("unsupported event")
        except (KeyError, ValueError, AttributeError, TypeError) as exc:
            raise ValueError(f"line {line}: {exc}") from exc
    if not last:
        raise ValueError("trace has no events")
    failed = False
    for rank in sorted(last):
        outstanding = len(active[rank])
        state = "FAIL" if outstanding or peaks[rank] > cap else "PASS"
        failed |= state == "FAIL"
        print(f"rank={rank} peak={peaks[rank]} completed={completed[rank]} "
              f"outstanding={outstanding} max_age_ns={max_age[rank]} {state}")
    return 1 if failed else 0

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace")
    parser.add_argument("--cap", type=int, required=True)
    args = parser.parse_args()
    if args.cap < 1:
        parser.error("--cap must be positive")
    try:
        with open(args.trace, newline="", encoding="utf-8") as stream:
            return audit(stream, args.cap)
    except (OSError, ValueError) as exc:
        print(f"audit error: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
