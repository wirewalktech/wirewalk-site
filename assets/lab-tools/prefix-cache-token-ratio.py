#!/usr/bin/env python3
"""Offline vLLM token-counter delta worksheet; no external requests."""
import argparse

def interval_ratio(hits0, queries0, hits1, queries1):
    if any(x < 0 for x in (hits0, queries0, hits1, queries1)):
        raise ValueError("negative counter")
    if hits0 > queries0 or hits1 > queries1:
        raise ValueError("hits exceed queries")
    dh, dq = hits1 - hits0, queries1 - queries0
    if dh < 0 or dq < 0 or dh > dq:
        raise ValueError("invalid interval or reset")
    return dh, dq

def display(hits, queries):
    if queries == 0:
        return f"{hits}/{queries} = unavailable"
    return f"{hits}/{queries} = {hits / queries:.1%}"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stream", action="append", nargs=4, type=int,
        metavar=("HITS0", "QUERIES0", "HITS1", "QUERIES1"),
        help="one unchanged counter generation over the common interval; repeat per engine",
    )
    args = parser.parse_args()
    samples = args.stream or [[2000, 4000, 2800, 5000], [1000, 3000, 1200, 5000]]
    try:
        deltas = [interval_ratio(*s) for s in samples]
    except ValueError as exc:
        parser.error(str(exc))
    for i, (hits, queries) in enumerate(deltas, 1):
        print(f"stream {i}: {display(hits, queries)}")
    print("combined " + display(sum(x[0] for x in deltas), sum(x[1] for x in deltas)))

if __name__ == "__main__":
    main()
