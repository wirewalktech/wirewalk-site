#!/usr/bin/env python3
"""Offline audit of simultaneous I/O demand on a fixed, declared window grid."""
import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

METRICS = ("read_bytes", "write_bytes", "metadata_ops")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")


def reject_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def obj(value, keys, label):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{label}: expected exactly {', '.join(keys)}")
    return value


def integer(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label}: integer >= {minimum} required")
    return value


def identifier(value, label):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError(f"{label}: use 1-64 ASCII identifier characters")
    return value


def audit(data):
    obj(data, ("cohort", "window_ms", "window_count", "sources",
               "caps_per_second", "rows"), "input")
    cohort = identifier(data["cohort"], "cohort")
    duration = integer(data["window_ms"], "window_ms", 1)
    windows = integer(data["window_count"], "window_count", 1)
    if not isinstance(data["sources"], list) or not data["sources"]:
        raise ValueError("sources must be a nonempty list")
    sources = [identifier(x, "source") for x in data["sources"]]
    if len(set(sources)) != len(sources):
        raise ValueError("duplicate source")
    # Bound memory/output for the intended offline acceptance worksheet.
    if windows * len(sources) > 100_000:
        raise ValueError("window/source grid exceeds 100000 cells")
    caps = obj(data["caps_per_second"], METRICS, "caps_per_second")
    for metric in METRICS:
        integer(caps[metric], f"cap {metric}")
    if not isinstance(data["rows"], list):
        raise ValueError("rows must be a list")
    lookup = {}
    source_set = set(sources)
    for i, row in enumerate(data["rows"]):
        obj(row, ("cohort", "source", "window", *METRICS), f"row {i}")
        if row["cohort"] != cohort:
            raise ValueError(f"row {i}: wrong cohort")
        source = identifier(row["source"], f"row {i} source")
        window = integer(row["window"], f"row {i} window")
        if source not in source_set or window >= windows:
            raise ValueError(f"row {i}: unknown source or window")
        key = (source, window)
        if key in lookup:
            raise ValueError(f"row {i}: duplicate source/window")
        lookup[key] = {m: integer(row[m], f"row {i} {m}") for m in METRICS}
    missing = [(s, w) for w in range(windows) for s in sources if (s, w) not in lookup]
    result = {"cohort": cohort, "window_ms": duration, "window_count": windows,
              "sources": sources, "received_cells": len(lookup),
              "expected_cells": windows * len(sources), "missing_cells": missing,
              "caps_per_second": caps, "peak": None, "violations": []}
    if missing:
        result["status"] = "HOLD_INCOMPLETE"
        return result
    peak = {}
    for metric in METRICS:
        totals = [sum(lookup[(s, w)][metric] for s in sources) for w in range(windows)]
        top = max(totals)
        # Compare integer counts without a floating-point rounding boundary.
        independent_peak_sum = sum(max(lookup[(s, w)][metric] for w in range(windows))
                                   for s in sources)
        for w, count in enumerate(totals):
            if count * 1000 > caps[metric] * duration:
                result["violations"].append({"metric": metric, "window": w,
                                             "count": count})
        peak[metric] = {
            "simultaneous_peak_count": top,
            "simultaneous_peak_windows": [w for w, count in enumerate(totals) if count == top],
            "simultaneous_peak_per_second_exact": str(Fraction(top * 1000, duration)),
            "independent_peak_sum_count": independent_peak_sum,
        }
    result["peak"] = peak
    result["status"] = "HOLD_CAP" if result["violations"] else "PASS_DECLARED_GRID"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicates)
        result = audit(data)
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "PASS_DECLARED_GRID" else 1


if __name__ == "__main__":
    sys.exit(main())
