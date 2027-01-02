#!/usr/bin/env python3
"""Offline fixed-plan binomial failure-rate gate. No network or file mutation."""
import json
import math
import re
import sys
from pathlib import Path

MAX_BYTES = 65536
MAX_N = 10000
MAX_STRATA = 16

class Invalid(ValueError):
    pass

def unique_pairs(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise Invalid("duplicate JSON key")
        obj[k] = v
    return obj

def reject_constant(_):
    raise Invalid("non-finite JSON number")

def number(x, low, high, label):
    if type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= high:
        raise Invalid(f"{label}: expected finite number between {low} and {high}")
    return float(x)

def integer(x, low, high, label):
    if type(x) is not int or not low <= x <= high:
        raise Invalid(f"{label}: expected integer between {low} and {high}")
    return x

def check_fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names):
        raise Invalid("unexpected or missing fields")

def logcdf(k, n, p):
    """Log P[X <= k]; X ~ Binomial(n,p), with stable log sum."""
    if p == 0 or k == n:
        return 0.0
    if p == 1:
        return -math.inf
    lp, lq = math.log(p), math.log1p(-p)
    term = n*lq
    terms = [term]
    for i in range(1, k+1):
        term += math.log(n-i+1) - math.log(i) + lp - lq
        terms.append(term)
    peak = max(terms)
    return min(0.0, peak + math.log(math.fsum(math.exp(t-peak) for t in terms)))

def upper(k, n, alpha):
    if k == n:
        return 1.0
    if k == 0:
        return -math.expm1(math.log(alpha)/n)
    loga = math.log(alpha)
    lo, hi = 0.0, 1.0
    for _ in range(52):
        mid = (lo+hi)/2
        if logcdf(k,n,mid) > loga:
            lo = mid
        else:
            hi = mid
    return hi

def zero_failure_plan(alpha, target):
    # Small positive tolerance means equality does not produce an optimistic count.
    return math.ceil((math.log(alpha)-1e-10)/math.log1p(-target))

def audit(doc):
    check_fields(doc, ["family_confidence", "plan_frozen_before_trials", "strata"])
    conf = number(doc["family_confidence"], .80, .999, "family_confidence")
    if type(doc["plan_frozen_before_trials"]) is not bool:
        raise Invalid("plan_frozen_before_trials: expected boolean")
    strata = doc["strata"]
    if type(strata) is not list or not 1 <= len(strata) <= MAX_STRATA:
        raise Invalid(f"strata: expected 1..{MAX_STRATA} entries")
    alpha = (1-conf)/len(strata)
    seen = set()
    results = []
    for s in strata:
        check_fields(s, ["id","trials","failures","target_failure_probability","iid_justified"])
        ident = s["id"]
        if type(ident) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", ident) or ident in seen:
            raise Invalid("invalid or duplicate stratum id")
        seen.add(ident)
        n = integer(s["trials"], 1, MAX_N, "trials")
        k = integer(s["failures"], 0, n, "failures")
        target = number(s["target_failure_probability"], 1e-6, .99, "target_failure_probability")
        if type(s["iid_justified"]) is not bool:
            raise Invalid("iid_justified: expected boolean")
        plan = zero_failure_plan(alpha,target)
        if not s["iid_justified"] or not doc["plan_frozen_before_trials"]:
            state = "hold-assumptions"
            bound = None
        else:
            bound = upper(k,n,alpha)
            # Conservative nonpass in a small numerical neighborhood of the cutoff.
            state = "eligible-for-review" if logcdf(k,n,target) <= math.log(alpha)-1e-10 else "hold-insufficient-evidence"
        results.append({"id":ident,"trials":n,"failures":k,
                        "target_failure_probability":target,
                        "conditional_upper_failure_probability":bound,
                        "planned_zero_failure_trials":plan,
                        "within_tool_trial_limit":plan <= MAX_N,
                        "status":state})
    return {"family_confidence":conf,"per_stratum_alpha":alpha,
            "status":"eligible-for-review" if all(r["status"]=="eligible-for-review" for r in results) else "hold",
            "strata":results}

def main():
    if len(sys.argv)!=2:
        print("usage: hpc-failure-risk-gate.py INPUT.json",file=sys.stderr)
        return 2
    try:
        with Path(sys.argv[1]).open("rb") as stream:
            raw=stream.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise Invalid("input exceeds 65536 bytes")
        obj=json.loads(raw.decode("utf-8"),object_pairs_hook=unique_pairs,parse_constant=reject_constant)
        result=audit(obj)
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        print(f"invalid input: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result["status"]=="eligible-for-review" else 1

if __name__=="__main__":
    raise SystemExit(main())
