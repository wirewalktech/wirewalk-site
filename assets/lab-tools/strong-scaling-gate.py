#!/usr/bin/env python3
"""Offline acceptance screen for fixed-work, paired HPC scaling runs."""
import argparse
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

FIELDS = {"block", "configuration", "work_id", "units", "seconds", "status"}
STATUS = {"accepted", "failed", "not_run"}
def finite(value, *, positive=False):
    number = float(value)
    if not math.isfinite(number) or (number <= 0 if positive else number < 0):
        raise ValueError("nonfinite or out-of-range numeric field")
    return number

def assess(path, baseline, required_speedup, max_unit_hours_ratio):
    required_speedup = finite(required_speedup, positive=True)
    max_unit_hours_ratio = finite(max_unit_hours_ratio, positive=True)
    by_config = defaultdict(dict)
    work = set()
    with Path(path).open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None or len(reader.fieldnames) != len(FIELDS) or set(reader.fieldnames) != FIELDS:
            raise ValueError("expected exact CSV header: " + ",".join(sorted(FIELDS)))
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("malformed CSV row")
            block, name, work_id = (row[k].strip() for k in ("block", "configuration", "work_id"))
            if not block or not name or not work_id:
                raise ValueError("blank identity field")
            if block in by_config[name]:
                raise ValueError("duplicate block/configuration")
            units = int(row["units"])
            if units <= 0:
                raise ValueError("units must be a positive integer")
            state = row["status"]
            if state not in STATUS:
                raise ValueError("unknown result status")
            seconds = finite(row["seconds"], positive=True) if state != "not_run" else None
            if state == "not_run" and row["seconds"].strip():
                raise ValueError("unrun entry must have blank seconds")
            by_config[name][block] = (units, seconds, state)
            work.add(work_id)
    if len(work) != 1 or baseline not in by_config or len(by_config) < 2:
        raise ValueError("need one work identity, a baseline and at least one candidate")
    for name, blocks in by_config.items():
        if len({r[0] for r in blocks.values()}) != 1:
            raise ValueError("allocation size changes within " + name)
    ref = by_config[baseline]
    if len(ref) < 3:
        raise ValueError("need at least three predeclared reference blocks")
    if any(r[2] != "accepted" for r in ref.values()):
        raise ValueError("baseline has an unaccepted block; repair the reference first")
    baseline_units = next(iter(ref.values()))[0]
    result = {}
    for name, blocks in sorted(by_config.items()):
        if name == baseline:
            continue
        if set(blocks) != set(ref):
            raise ValueError("block identities differ for " + name)
        candidate_units = next(iter(blocks.values()))[0]
        if candidate_units <= baseline_units:
            raise ValueError("strong scaling candidate must allocate more units than baseline")
        unavailable = [k for k, v in sorted(blocks.items()) if v[2] != "accepted"]
        if unavailable:
            result[name] = {"decision": "hold", "unaccepted_blocks": unavailable}
            continue  # do not silently report successful-only speedup
        speedups = [ref[k][1] / blocks[k][1] for k in sorted(ref)]
        unit_ratio = candidate_units / baseline_units
        ratios = [unit_ratio / speedup for speedup in speedups if speedup > 0]
        if len(ratios) != len(speedups) or not all(math.isfinite(x) and x > 0 for x in speedups + ratios):
            raise ValueError("computed ratio out of range for " + name)
        min_speedup, max_ratio = min(speedups), max(ratios)
        median_speedup = statistics.median(speedups)
        median_efficiency = median_speedup / unit_ratio
        if not all(math.isfinite(x) for x in (median_speedup, median_efficiency)):
            raise ValueError("computed median out of range for " + name)
        # Explicit deterministic screen; no claim of population inference.
        decision = "pass" if min_speedup >= required_speedup and max_ratio <= max_unit_hours_ratio else "hold"
        result[name] = {"decision": decision, "blocks": len(speedups),
                        "median_paired_speedup": round(median_speedup, 6),
                        "minimum_paired_speedup": round(min_speedup, 6),
                        "median_paired_scaling_efficiency": round(median_efficiency, 6),
                        "maximum_paired_allocation_hours_ratio": round(max_ratio, 6),
                        "baseline_units": baseline_units, "candidate_units": candidate_units}
    return {"work_id": next(iter(work)), "baseline": baseline,
            "gates": {"minimum_speedup_each_block": required_speedup,
                      "maximum_allocation_hours_ratio_each_block": max_unit_hours_ratio},
            "candidates": result}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("register", type=Path)
    p.add_argument("--baseline", required=True)
    p.add_argument("--minimum-speedup", type=float, required=True)
    p.add_argument("--max-hours-ratio", type=float, required=True)
    args = p.parse_args()
    try:
        report = assess(args.register, args.baseline, args.minimum_speedup, args.max_hours_ratio)
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        print("Invalid register: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    return int(any(r["decision"] != "pass" for r in report["candidates"].values()))
if __name__ == "__main__":
    raise SystemExit(main())
