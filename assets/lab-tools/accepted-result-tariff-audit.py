#!/usr/bin/env python3
"""Offline comparison of proposed per-allocation tariffs and accepted result sets."""
import argparse
import json
from fractions import Fraction
from pathlib import Path
import sys

BOUND = 10**12
MAX_ROWS = 100000

def require_keys(item, keys, label):
    if not isinstance(item, dict) or set(item) != set(keys):
        raise ValueError(f"{label}: expected exactly {', '.join(keys)}")

def integer(v, label, minimum=0):
    if type(v) is not int or not minimum <= v <= BOUND:
        raise ValueError(f"{label}: expected integer {minimum}..{BOUND}")
    return v

def identifier(v, label):
    if not isinstance(v,str) or not v or len(v)>128 or v.strip()!=v:
        raise ValueError(f"{label}: expected nonempty identifier (max 128 chars)")
    return v

def rows(v,label):
    if not isinstance(v,list) or len(v)>MAX_ROWS:
        raise ValueError(f"{label}: expected bounded list")
    return v

def audit(data):
    require_keys(data,["currency","required_members","offers"],"input")
    currency=identifier(data["currency"],"currency")
    members=[identifier(m,"required member") for m in rows(data["required_members"],"required members")]
    required=set(members)
    if not required or len(required)!=len(members):
        raise ValueError("required_members must be nonempty and unique")
    offers=rows(data["offers"],"offers")
    if not offers: raise ValueError("expected at least one offer")
    results=[]; offer_ids=set()
    for o in offers:
        require_keys(o,["id","billing_unit","quantum_seconds","microcurrency_per_unit_quantum","fixed_microcurrency","attempts"],"offer")
        oid=identifier(o["id"],"offer id")
        if oid in offer_ids: raise ValueError("duplicate offer id")
        offer_ids.add(oid)
        unit=identifier(o["billing_unit"],"billing unit")
        q=integer(o["quantum_seconds"],"quantum_seconds",1)
        rate=integer(o["microcurrency_per_unit_quantum"],"rate")
        fixed=integer(o["fixed_microcurrency"],"fixed cost")
        seen=set(); accepted=set(); duplicate_acceptance=0
        duration_units=0; rounded_quanta=0; cost=0; rejected=0
        for a in rows(o["attempts"],"attempts"):
            require_keys(a,["id","member","allocated_units","billable_seconds","accepted"],"attempt")
            aid=identifier(a["id"],"attempt id")
            if aid in seen: raise ValueError(f"{oid}: duplicate attempt id {aid}")
            seen.add(aid)
            m=identifier(a["member"],"member")
            if m not in required: raise ValueError(f"{oid}: member not in common cohort: {m}")
            n=integer(a["allocated_units"],"allocated units",1)
            sec=integer(a["billable_seconds"],"billable seconds",1)
            ok=a["accepted"]
            if type(ok) is not bool: raise ValueError("accepted must be Boolean")
            quanta=(sec+q-1)//q*n
            duration_units+=sec*n;rounded_quanta+=quanta;cost+=quanta*rate
            if ok:
                if m in accepted:duplicate_acceptance+=1
                accepted.add(m)
            else:rejected+=1
        missing=sorted(required-accepted)
        total=fixed+cost
        ratio=Fraction(total,len(accepted)) if accepted else None
        results.append({"id":oid,"billing_unit":unit,"attempts":len(seen),"rejected_attempts":rejected,
            "duplicate_accepted_attempts":duplicate_acceptance,"accepted_members":len(accepted),
            "missing_members":missing,"complete_cohort":not missing,
            "unrounded_unit_seconds":duration_units,"rounded_unit_quanta":rounded_quanta,
            "variable_microcurrency":cost,"fixed_microcurrency":fixed,"total_microcurrency":total,
            "microcurrency_per_accepted_member_exact":str(ratio) if ratio is not None else None})
    complete=[r for r in results if r["complete_cohort"]]
    # Identical denominators for complete cohorts; no ranking of incomplete results.
    rank=sorted(complete,key=lambda r:(r["total_microcurrency"],r["id"]))
    return {"currency":currency,"required_member_count":len(members),
        "all_offers_complete":len(complete)==len(results),
        "complete_cohort_cost_order":[r["id"] for r in rank],"offers":results}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);a=p.parse_args()
    try:
        if a.input.stat().st_size>20_000_000:raise ValueError("input exceeds 20 MB")
        def unique(pairs):
            d={}
            for k,v in pairs:
                if k in d:raise ValueError("duplicate JSON key")
                d[k]=v
            return d
        result=audit(json.loads(a.input.read_text(encoding="utf-8"),object_pairs_hook=unique))
    except (OSError,ValueError,UnicodeError,RecursionError) as e:
        print(f"Invalid input: {e}",file=sys.stderr);return 2
    print(json.dumps(result,indent=2))
    return 0 if result["all_offers_complete"] else 1

if __name__=="__main__":sys.exit(main())
