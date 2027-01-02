#!/usr/bin/env python3
"""Offline bounded interval gate for cross-clock HPC event timing (MIT)."""
import argparse
import json
import re
import sys

LIMIT = 262144
MAX_EVENTS = 2048
MAX_CHECKS = 4096
MAX_MAGNITUDE = 2**60
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def fields(obj, expected):
    if type(obj) is not dict or set(obj) != set(expected):
        raise ValueError("unexpected or missing fields")


def ident(x):
    if type(x) is not str or not IDENT.fullmatch(x):
        raise ValueError("invalid identifier")
    return x


def integer(x, low=-MAX_MAGNITUDE, high=MAX_MAGNITUDE):
    if type(x) is not int or not low <= x <= high:
        raise ValueError("invalid integer nanoseconds")
    return x


def audit(data):
    fields(data, ("revision", "reference", "events", "checks"))
    revision = ident(data["revision"])
    reference = ident(data["reference"])
    events, checks = data["events"], data["checks"]
    if type(events) is not list or not 1 <= len(events) <= MAX_EVENTS:
        raise ValueError("invalid event count")
    if type(checks) is not list or not 1 <= len(checks) <= MAX_CHECKS:
        raise ValueError("invalid check count")
    intervals = {}
    for event in events:
        fields(event, ("id", "clock", "calibration", "reported_ns",
                       "offset_low_ns", "offset_high_ns", "capture_uncertainty_ns"))
        name = ident(event["id"])
        if name in intervals:
            raise ValueError("duplicate event")
        clock = ident(event["clock"])
        calibration = ident(event["calibration"])
        nominal = integer(event["reported_ns"])
        lo, hi = integer(event["offset_low_ns"]), integer(event["offset_high_ns"])
        error = integer(event["capture_uncertainty_ns"], 0)
        if lo > hi:
            raise ValueError("reversed offset bounds")
        intervals[name] = {
            "id": name, "clock": clock, "calibration": calibration,
            "reference_low_ns": nominal + lo - error,
            "reference_high_ns": nominal + hi + error,
        }
    results, used = [], set()
    counts = {"pass": 0, "fail": 0, "indeterminate": 0}
    for check in checks:
        fields(check, ("id", "start", "end", "minimum_ns", "maximum_ns"))
        cid = ident(check["id"])
        start, end = ident(check["start"]), ident(check["end"])
        if cid in used or start == end or start not in intervals or end not in intervals:
            raise ValueError("duplicate check, self-check or missing event")
        used.add(cid)
        lower = integer(check["minimum_ns"], 0)
        upper = integer(check["maximum_ns"], 0)
        if lower > upper:
            raise ValueError("reversed acceptance bounds")
        a, b = intervals[start], intervals[end]
        lo = b["reference_low_ns"] - a["reference_high_ns"]
        hi = b["reference_high_ns"] - a["reference_low_ns"]
        if hi < lower or lo > upper:
            status = "fail"
        elif lower <= lo <= hi <= upper:
            status = "pass"
        else:
            status = "indeterminate"
        counts[status] += 1
        results.append({"id": cid, "start": start, "end": end,
                        "elapsed_low_ns": lo, "elapsed_high_ns": hi,
                        "minimum_ns": lower, "maximum_ns": upper, "status": status})
    return {"revision": revision, "reference": reference,
            "status": "hold" if counts["fail"] or counts["indeterminate"] else "eligible_for_review",
            "counts": counts, "events": list(intervals.values()), "checks": results}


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
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print("Invalid manifest: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return int(result["status"] == "hold")


if __name__ == "__main__":
    sys.exit(main())
