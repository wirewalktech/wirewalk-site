#!/usr/bin/env python3
"""Offline average-power envelope planning; no hardware control."""
import argparse
import json
import re
import sys
from pathlib import Path

MAX_BYTES = 2**20
MAX_LANES = 512
MAX_COMPONENTS = 64
MAX_ABS = 1_000_000  # millidB/millidBm, deliberately bounded input
IDENTITY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}\Z")

class Invalid(ValueError):
    pass

def require(ok, msg):
    if not ok:
        raise Invalid(msg)

def pairs(items):
    result = {}
    for key, val in items:
        require(key not in result, f"duplicate key {key}")
        result[key] = val
    return result

def shape(obj, keys, label):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), f"{label}: wrong fields")
    return obj

def ident(value):
    require(isinstance(value, str) and IDENTITY.fullmatch(value), "invalid identity")
    return value

def integer(value, nonnegative=False):
    require(type(value) is int and (-MAX_ABS <= value <= MAX_ABS)
            and (not nonnegative or value >= 0), "integer out of range")
    return value

def interval(value, nonnegative=False):
    require(isinstance(value, list) and len(value) == 2, "invalid interval")
    lo, hi = (integer(x, nonnegative) for x in value)
    require(lo <= hi, "reversed interval")
    return lo, hi

def roster(values, limit):
    require(isinstance(values, list) and 0 < len(values) <= limit, "roster size")
    keys = [ident(v) for v in values]
    require(len(keys) == len(set(keys)), "duplicate roster member")
    return keys

def rows_by_id(rows, expected, limit):
    require(isinstance(rows, list) and len(rows) <= limit, "row count")
    result = {}
    for row in rows:
        require(isinstance(row, dict) and "id" in row, "row needs id")
        key = ident(row["id"])
        require(key in expected and key not in result, f"unexpected or duplicate row: {key}")
        result[key] = row
    return result

def classify(power, allowed):
    lo, hi = power
    floor, ceiling = allowed
    if hi < floor:
        return "fail-low"
    if lo > ceiling:
        return "fail-high"
    if floor <= lo and hi <= ceiling:
        return "pass"
    return "indeterminate"

def audit(doc):
    shape(doc, "revision unit metric expected_lanes lanes", "manifest")
    rev = ident(doc["revision"])
    require(doc["unit"] == "millidecibel" and doc["metric"] == "average-optical-power", "unsupported units/metric")
    expected = roster(doc["expected_lanes"], MAX_LANES)
    lanes = rows_by_id(doc["lanes"], expected, MAX_LANES)
    out = []
    for lane in expected:
        entry = lanes.get(lane)
        if entry is None:
            out.append({"id":lane,"decision":"indeterminate","missing":["lane"]})
            continue
        shape(entry, "id tx_mdbm rx_allowed_mdbm rx_guard_mdb expected_components components", lane)
        tx = interval(entry["tx_mdbm"])
        rx = interval(entry["rx_allowed_mdbm"])
        guard = integer(entry["rx_guard_mdb"], True)
        allowed = rx[0]+guard, rx[1]-guard
        require(allowed[0] <= allowed[1], f"{lane}: guard collapses receive window")
        component_ids = roster(entry["expected_components"], MAX_COMPONENTS)
        components = rows_by_id(entry["components"], component_ids, MAX_COMPONENTS)
        missing = []
        intervals = []
        for key in component_ids:
            component = components.get(key)
            if component is None:
                missing.append(key)
            else:
                shape(component, "id loss_mdb", f"{lane}/{key}")
                if component["loss_mdb"] is None:
                    missing.append(key)
                else:
                    intervals.append(interval(component["loss_mdb"], True))
        row = {"id":lane,"tx_mdbm":tx,"guarded_rx_mdbm":allowed}
        if missing:
            row.update(decision="indeterminate", missing=missing)
        else:
            loss = (sum(i[0] for i in intervals), sum(i[1] for i in intervals))
            power = (tx[0]-loss[1], tx[1]-loss[0])
            row.update(loss_mdb=loss,predicted_rx_mdbm=power,
                       lower_headroom_mdb=power[0]-allowed[0],upper_headroom_mdb=allowed[1]-power[1],
                       decision=classify(power,allowed))
        out.append(row)
    results = [r["decision"] for r in out]
    return {"revision":rev,"lanes":out,"decision":("pass" if all(x=="pass" for x in results)
            else "fail" if any(x.startswith("fail-") for x in results) else "hold")}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    a=p.parse_args(argv)
    try:
        with a.manifest.open("rb") as f:
            raw=f.read(MAX_BYTES+1)
        require(len(raw)<=MAX_BYTES, "manifest too large")
        doc=json.loads(raw,object_pairs_hook=pairs)
        out=audit(doc)
    except (Invalid,ValueError,TypeError,UnicodeError,RecursionError,OSError) as e:
        print(f"invalid input: {e}",file=sys.stderr)
        return 2
    print(json.dumps(out,indent=2))
    return 0 if out["decision"]=="pass" else 1

if __name__=="__main__":
    raise SystemExit(main())
