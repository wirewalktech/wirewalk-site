#!/usr/bin/env python3
"""Bound observed successful latency quantile and offered-cohort deadline success.
Offline integer arithmetic, no interpolation, no telemetry capture."""
import argparse
import json
import re
import sys

MAX_BYTES = 1_048_576
MAX_VALUE = 2**63 - 1
MAX_SHARDS = 512
MAX_BINS = 4096
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"duplicate field: {k}")
        result[k] = v
    return result


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("missing or unknown fields")


def ident(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("invalid identifier")
    return value


def num(value, low=0, high=MAX_VALUE):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("integer outside declared bounds")
    return value


def ratio(obj):
    fields(obj, ("numerator", "denominator"))
    den = num(obj["denominator"], 1, 1_000_000)
    return num(obj["numerator"], 1, den), den


def kth(points, rank, *, unbounded_last=False):
    """Weighted rank, rank is one based. None denotes no finite upper bound."""
    for value, count in sorted(points, key=lambda p: (p[0] is None, p[0] or 0)):
        if rank <= count:
            if value is None and not unbounded_last:
                raise ValueError("unbounded lower endpoint")
            return value
        rank -= count
    raise ValueError("rank outside observed count")


def compare_ratio(lo, hi, total, n, d):
    if not total:
        return "indeterminate"
    if lo*d >= total*n:
        return "pass"
    if hi*d < total*n:
        return "fail"
    return "indeterminate"


def audit(obj):
    fields(obj, ("revision", "cohort", "unit", "expected_shards", "deadline_ns",
                 "required_success", "quantile", "quantile_limit_ns", "shards"))
    revision, cohort = ident(obj["revision"]), ident(obj["cohort"])
    if obj["unit"] != "ns":
        raise ValueError("unit must be ns")
    deadline = num(obj["deadline_ns"])
    qlimit = num(obj["quantile_limit_ns"])
    rn, rd = ratio(obj["required_success"])
    qn, qd = ratio(obj["quantile"])
    roster = obj["expected_shards"]
    if type(roster) is not list or not 1 <= len(roster) <= MAX_SHARDS:
        raise ValueError("invalid shard roster size")
    roster = [ident(x) for x in roster]
    if len(set(roster)) != len(roster):
        raise ValueError("duplicate roster ID")
    shards = obj["shards"]
    if type(shards) is not list or len(shards) != len(roster):
        raise ValueError("missing or extra shard rows")
    total = successes = failures = missing = definitely = possibly = 0
    low_points, high_points, seen = [], [], set()
    nbins = 0
    for shard in shards:
        fields(shard, ("id", "offered", "failed", "missing", "bins"))
        sid = ident(shard["id"])
        if sid not in roster or sid in seen:
            raise ValueError("unexpected or duplicate shard")
        seen.add(sid)
        offered, failed, unknown = (num(shard[k]) for k in ("offered", "failed", "missing"))
        bins = shard["bins"]
        if type(bins) is not list:
            raise ValueError("bins must be an array")
        nbins += len(bins)
        if nbins > MAX_BINS:
            raise ValueError("too many intervals")
        prev = -1
        observed = 0
        for b in bins:
            fields(b, ("low_ns", "high_ns", "count"))
            lo = num(b["low_ns"])
            hi = None if b["high_ns"] is None else num(b["high_ns"], lo)
            count = num(b["count"], 1)
            if prev is None or lo <= prev:
                raise ValueError("intervals within a shard overlap or are unsorted")
            prev = hi
            observed += count
            low_points.append((lo, count))
            high_points.append((hi, count))
            if hi is not None and hi <= deadline:
                definitely += count
            if lo <= deadline:
                possibly += count
        if offered != observed + failed + unknown:
            raise ValueError("offered count does not reconcile")
        total += offered
        successes += observed
        failures += failed
        missing += unknown
        if total > MAX_VALUE:
            raise ValueError("total count exceeds bound")
    assert seen == set(roster)
    upper_deadline = possibly + missing
    ds = compare_ratio(definitely, upper_deadline, total, rn, rd)
    if successes:
        rank = (successes*qn + qd - 1)//qd
        qlo = kth(low_points, rank)
        qhi = kth(high_points, rank, unbounded_last=True)
        qs = "pass" if qhi is not None and qhi <= qlimit else "fail" if qlo > qlimit else "indeterminate"
    else:
        rank = qlo = qhi = None
        qs = "indeterminate"
    return {
        "revision": revision, "cohort": cohort,
        "offered": total, "observed_success": successes, "failed": failures, "missing": missing,
        "deadline": {"limit_ns": deadline, "definite_success_count": definitely,
                     "possible_success_count": upper_deadline, "denominator": total,
                     "required_success": obj["required_success"], "decision": ds},
        "quantile": {"population": "observed_success_only", "rank": rank,
                     "lower_ns": qlo, "upper_ns": qhi, "limit_ns": qlimit,
                     "fraction": obj["quantile"], "decision": qs},
        "decision": "eligible_for_review" if ds == qs == "pass" else "hold"
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest")
    a = p.parse_args(argv)
    try:
        with open(a.manifest, "rb") as f:
            raw = f.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES:
            raise ValueError("manifest exceeds byte limit")
        r = audit(json.loads(raw.decode("utf-8"), object_pairs_hook=unique))
    except (OSError, ValueError, OverflowError, RecursionError) as e:
        print(f"invalid manifest: {e}", file=sys.stderr)
        return 2
    print(json.dumps(r, indent=2))
    return 0 if r["decision"] == "eligible_for_review" else 1


if __name__ == "__main__":
    raise SystemExit(main())
