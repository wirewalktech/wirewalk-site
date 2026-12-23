#!/usr/bin/env python3
"""Offline matched-repeat screen for workload goodput under an IT power limit."""
import argparse
import csv
import math
import sys
from collections import defaultdict

FIELDS = ["configuration", "repeat", "peak_it_w", "energy_wh", "duration_s",
          "accepted_work", "p99_ms", "quality_pass"]


def number(value, name, positive=False):
    result = float(value)
    if not math.isfinite(result) or result < 0 or (positive and result == 0):
        raise ValueError(f"invalid {name}")
    return result


def audit(args):
    budget = number(args.budget_w, "budget", True)
    reserve = number(args.reserve_w, "reserve")
    max_p99 = number(args.max_p99_ms, "p99 limit", True)
    min_goodput = number(args.min_goodput, "minimum goodput", True)
    limit = budget - reserve
    if limit <= 0:
        raise ValueError("reserve must be below budget")
    groups = defaultdict(dict)
    with open(args.csv, newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS:
            raise ValueError("invalid CSV header")
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("malformed row")
            config, repeat = row["configuration"].strip(), row["repeat"].strip()
            if not config or not repeat or repeat in groups[config]:
                raise ValueError("empty or duplicate configuration/repeat")
            peak = number(row["peak_it_w"], "peak_it_w", True)
            energy = number(row["energy_wh"], "energy_wh", True)
            duration = number(row["duration_s"], "duration_s", True)
            work = number(row["accepted_work"], "accepted_work")
            p99 = number(row["p99_ms"], "p99_ms")
            quality = row["quality_pass"].strip().lower()
            if quality not in ("true", "false"):
                raise ValueError("quality_pass must be true or false")
            average = 3600 * energy / duration
            goodput = work / duration
            if not all(math.isfinite(v) for v in (average, goodput)) or average > peak * (1 + 1e-6):
                raise ValueError("inconsistent energy, duration or peak")
            groups[config][repeat] = (peak, energy, duration, work, p99, quality == "true")
    if len(groups) < 2:
        raise ValueError("at least two configurations required")
    repeats = set(next(iter(groups.values())))
    if len(repeats) < 3 or any(set(rows) != repeats for rows in groups.values()):
        raise ValueError("at least three matched repeats required")
    outcomes = []
    for config, rows in sorted(groups.items()):
        values = list(rows.values())
        peak = max(v[0] for v in values)
        goodput = min(v[3] / v[2] for v in values)
        tail = max(v[4] for v in values)
        efficiency = 1000 * math.fsum(v[3] for v in values) / math.fsum(v[1] for v in values)
        if not math.isfinite(efficiency):
            raise ValueError("nonfinite aggregate")
        failures = []
        if peak > limit:
            failures.append("power")
        if goodput < min_goodput:
            failures.append("goodput")
        if tail > max_p99:
            failures.append("p99")
        if not all(v[5] for v in values):
            failures.append("quality")
        outcomes.append((config, peak, goodput, tail, efficiency, failures))
    print(f"matched_repeats={len(repeats)} it_limit_w={limit:g}")
    for config, peak, goodput, tail, efficiency, failures in outcomes:
        verdict = "FAIL:" + ",".join(failures) if failures else "PASS"
        print(f"{config}: peak_w={peak:g} min_goodput={goodput:.2f} "
              f"max_p99_ms={tail:g} work_per_kwh={efficiency:.1f} {verdict}")
    eligible = sorted((r for r in outcomes if not r[-1]), key=lambda r: (-r[2], r[0]))
    print("qualified_rank=" + (",".join(r[0] for r in eligible) if eligible else "none"))
    print("SCREEN PASS" if eligible else "SCREEN FAIL")
    return 0 if eligible else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("--budget-w", required=True)
    parser.add_argument("--reserve-w", required=True)
    parser.add_argument("--max-p99-ms", required=True)
    parser.add_argument("--min-goodput", required=True)
    try:
        return audit(parser.parse_args())
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        print(f"INPUT ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
