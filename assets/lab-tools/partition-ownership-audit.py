#!/usr/bin/env python3
"""Audit declared one-dimensional write ownership and clipped read halos offline."""
import json
import sys
from collections import defaultdict
from pathlib import Path

MAX_BYTES = 262144
MAX_INDEX = 2**63 - 1
MAX_SHARDS = 2048


class Invalid(ValueError):
    pass


def unique_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise Invalid(f"duplicate field: {k}")
        out[k] = v
    return out


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names):
        raise Invalid(f"expected fields {', '.join(names)}")


def integer(value, name, low=0, high=MAX_INDEX):
    if type(value) is not int or not low <= value <= high:
        raise Invalid(f"{name}: integer outside [{low}, {high}]")
    return value


def interval(value, name, length):
    if not isinstance(value, list) or len(value) != 2:
        raise Invalid(f"{name}: expected [start, end]")
    a, b = (integer(x, name, 0, length) for x in value)
    if a >= b:
        raise Invalid(f"{name}: empty or reversed interval")
    return a, b


def audit(data):
    fields(data, ("revision", "length", "left_radius", "right_radius", "shards"))
    revision = data["revision"]
    if not isinstance(revision, str) or not 1 <= len(revision) <= 80 or not all(c.isascii() and (c.isalnum() or c in "-_.") for c in revision):
        raise Invalid("revision: use 1-80 ASCII alphanumerics, hyphen, period or underscore")
    n = integer(data["length"], "length", 1)
    left = integer(data["left_radius"], "left_radius", 0, n)
    right = integer(data["right_radius"], "right_radius", 0, n)
    shards = data["shards"]
    if not isinstance(shards, list) or not 1 <= len(shards) <= MAX_SHARDS:
        raise Invalid("shards: expected 1-2048 records")
    events = defaultdict(int, {0: 0, n: 0})
    ids = set()
    checks = []
    read_elements = 0
    for row in shards:
        fields(row, ("id", "write", "read"))
        ident = row["id"]
        if not isinstance(ident, str) or not 1 <= len(ident) <= 80 or not all(c.isascii() and (c.isalnum() or c in "-_.") for c in ident):
            raise Invalid("shard id: malformed")
        if ident in ids:
            raise Invalid(f"duplicate shard id {ident}")
        ids.add(ident)
        a, b = interval(row["write"], f"{ident}.write", n)
        x, y = interval(row["read"], f"{ident}.read", n)
        need_a, need_b = max(0, a-left), min(n, b+right)
        events[a] += 1
        events[b] -= 1
        read_elements += y-x
        checks.append({"id": ident, "write": [a,b], "read": [x,y],
                       "required_read": [need_a,need_b],
                       "read_covers_required": x <= need_a and y >= need_b})
    previous, active = 0, 0
    spans = []
    gaps, overlaps = 0, 0
    for coordinate in sorted(events):
        if coordinate > previous and active != 1:
            width = coordinate-previous
            if active == 0:
                gaps += width
            else:
                overlaps += width
            if spans and spans[-1]["end"] == previous and spans[-1]["writers"] == active:
                spans[-1]["end"] = coordinate
            else:
                spans.append({"start": previous, "end": coordinate, "writers": active})
        active += events[coordinate]
        previous = coordinate
    assert active == 0 and previous == n
    missing = sum(not c["read_covers_required"] for c in checks)
    return {"revision": revision, "status": "hold" if gaps or overlaps or missing else "eligible-for-review",
            "length": n, "unowned_elements": gaps, "multiply_owned_elements": overlaps,
            "invalid_ownership_spans": spans, "shards_missing_required_read": missing,
            "declared_read_elements_including_duplicates": read_elements,
            "shards": checks}


def main(argv):
    try:
        if len(argv) != 2:
            raise Invalid("usage: partition-ownership-audit.py MANIFEST.json")
        with Path(argv[1]).open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise Invalid("manifest exceeds byte cap")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
        report = audit(data)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(report["status"] == "hold")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
