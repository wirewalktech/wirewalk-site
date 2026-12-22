#!/usr/bin/env python3
"""Offline matched-run training acceptance screen. Python 3.9+; standard library."""
import argparse
import csv
import math
import statistics
import sys
from pathlib import Path

def bounded(value):
    n = float(value)
    if not math.isfinite(n) or not 0 <= n <= 1:
        raise ValueError("accuracy and tolerances must be finite fractions in [0,1]")
    return n

def audit(path, min_pairs, floor, mean_drop, pair_drop):
    rows = {}
    with path.open(newline="", encoding="utf-8") as fd:
        reader = csv.DictReader(fd)
        if reader.fieldnames != ["seed", "configuration", "accuracy"]:
            raise ValueError("required header: seed,configuration,accuracy")
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("malformed CSV row")
            seed, config = row["seed"].strip(), row["configuration"]
            if not seed or config not in {"baseline", "candidate"}:
                raise ValueError("nonempty seed and baseline/candidate required")
            key = (seed, config)
            if key in rows:
                raise ValueError(f"duplicate pair member: {seed}/{config}")
            rows[key] = bounded(row["accuracy"])
    seeds = sorted({s for s, _ in rows})
    if len(seeds) < min_pairs:
        raise ValueError(f"at least {min_pairs} complete seed pairs required")
    if len(rows) != 2 * len(seeds):
        raise ValueError("each seed requires one baseline and one candidate")
    base = [rows[s, "baseline"] for s in seeds]
    cand = [rows[s, "candidate"] for s in seeds]
    deltas = [c - b for b, c in zip(base, cand)]
    # Small allowance for floating-point representation at the declared boundary.
    eps = 1e-12
    gates = {
        "baseline_floor": min(base) + eps >= floor,
        "candidate_floor": min(cand) + eps >= floor,
        "mean_delta": statistics.mean(deltas) + eps >= -mean_drop,
        "worst_pair": min(deltas) + eps >= -pair_drop,
    }
    print(f"matched_pairs={len(seeds)}")
    for label, values in (("baseline", base), ("candidate", cand)):
        print(f"{label}: mean={statistics.mean(values)*100:.3f}% "
              f"min={min(values)*100:.3f}% max={max(values)*100:.3f}% "
              f"sample_sd={statistics.stdev(values)*100:.3f}pp")
    print(f"paired_delta: mean={statistics.mean(deltas)*100:+.3f}pp "
          f"worst={min(deltas)*100:+.3f}pp")
    for name, passed in gates.items():
        print(f"{name}: {'PASS' if passed else 'FAIL'}")
    print("SCREEN PASS" if all(gates.values()) else "SCREEN FAIL")
    return 0 if all(gates.values()) else 1

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("--min-pairs", type=int, default=3)
    p.add_argument("--floor", type=float, required=True, help="minimum accuracy fraction in every run")
    p.add_argument("--max-mean-drop", type=float, required=True, help="absolute fraction, not relative drop")
    p.add_argument("--max-pair-drop", type=float, required=True, help="absolute fraction, not relative drop")
    args = p.parse_args()
    try:
        if args.min_pairs < 3:
            raise ValueError("min-pairs must be at least 3")
        return audit(args.csv, args.min_pairs, bounded(args.floor),
                     bounded(args.max_mean_drop), bounded(args.max_pair_drop))
    except (OSError, ValueError, csv.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
