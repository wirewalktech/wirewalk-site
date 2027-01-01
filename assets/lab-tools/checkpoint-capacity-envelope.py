#!/usr/bin/env python3
"""Offline checkpoint occupancy and retained-generation audit; no network or I/O beyond input."""
import argparse
import json
import sys
from pathlib import Path

MAX_INPUT = 2_000_000
MAX_VALUE = 10**24
MAX_EVENTS = 10000

def check(condition, message):
    if not condition:
        raise ValueError(message)

def keys(d, expected, context):
    check(isinstance(d, dict) and set(d) == set(expected), f"{context}: expected keys {', '.join(expected)}")

def integer(x, context, minimum=0, maximum=MAX_VALUE):
    check(type(x) is int and minimum <= x <= maximum, f"{context}: integer outside allowed range")
    return x

def label(x, context):
    check(isinstance(x, str) and 0 < len(x) <= 128 and x.strip() == x and x.isprintable(), f"{context}: invalid identifier")
    return x

def unique_pairs(pairs):
    out = {}
    for k, v in pairs:
        check(k not in out, "duplicate JSON key")
        out[k] = v
    return out

def load_model(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_INPUT + 1)
    check(len(raw) <= MAX_INPUT, "input exceeds 2 MB")
    return json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("non-finite JSON constant")))

def audit(model):
    keys(model, ("pools","workloads","events"), "model")
    pools = model["pools"]
    workloads = model["workloads"]
    events = model["events"]
    check(isinstance(pools, dict) and 1 <= len(pools) <= 128, "pools: 1..128 required")
    check(isinstance(workloads, dict) and 1 <= len(workloads) <= 128, "workloads: 1..128 required")
    check(isinstance(events, list) and 1 <= len(events) <= MAX_EVENTS, "events: 1..10000 required")
    limit, usage = {}, {}
    for p, spec in pools.items():
        label(p, "pool")
        keys(spec, ("usable_bytes", "baseline_bytes"), f"pool {p}")
        limit[p] = integer(spec["usable_bytes"], f"pool {p} usable", 1)
        usage[p] = integer(spec["baseline_bytes"], f"pool {p} baseline")
    minima = {}
    for w, spec in workloads.items():
        label(w, "workload")
        keys(spec, ("minimum_committed",), f"workload {w}")
        minima[w] = integer(spec["minimum_committed"], f"workload {w} minimum", 1, MAX_EVENTS)
    peak = usage.copy()
    peak_at = {p: 0 for p in pools}
    gens, durable = {}, {w:0 for w in workloads}
    findings = []
    for p in pools:
        if usage[p] > limit[p]:
            findings.append({"kind":"capacity", "event":0, "pool":p, "used_bytes":usage[p], "limit_bytes":limit[p]})
    last_time = -1
    for ix, event in enumerate(events, 1):
        check(isinstance(event,dict), f"event {ix}: object required")
        op = event.get("op")
        check(op in ("reserve","commit","abort","delete"), f"event {ix}: unknown op")
        keys(event, ("time_s","op","workload","generation","bytes_by_pool") if op == "reserve" else ("time_s","op","workload","generation"), f"event {ix}")
        t = integer(event["time_s"], f"event {ix} time")
        check(t >= last_time, f"event {ix}: time reverses")
        last_time = t
        w = label(event["workload"], f"event {ix} workload")
        g = label(event["generation"], f"event {ix} generation")
        check(w in minima, f"event {ix}: unknown workload")
        k = (w,g)
        if op == "reserve":
            check(k not in gens, f"event {ix}: reused generation ID")
            amounts = event["bytes_by_pool"]
            check(isinstance(amounts,dict) and amounts and set(amounts) <= set(pools), f"event {ix}: invalid pool allocation")
            a = {p:integer(b, f"event {ix} {p} bytes",1) for p,b in amounts.items()}
            gens[k] = {"state":"reserved","bytes":a}
            for p,b in a.items():
                usage[p] += b
                if usage[p] > peak[p]:
                    peak[p], peak_at[p] = usage[p], ix
                if usage[p] > limit[p]:
                    findings.append({"kind":"capacity","event":ix,"pool":p,"used_bytes":usage[p],"limit_bytes":limit[p]})
        else:
            check(k in gens, f"event {ix}: generation not reserved")
            rec = gens[k]
            state = rec["state"]
            if op == "commit":
                check(state == "reserved", f"event {ix}: commit requires reserved state")
                rec["state"] = "committed"
                durable[w] += 1
            elif op == "abort":
                check(state == "reserved", f"event {ix}: abort requires reserved state")
                rec["state"] = "aborted"
            else:
                check(state in ("committed","aborted"), f"event {ix}: delete requires commit or abort")
                if state == "committed":
                    durable[w] -= 1
                    if durable[w] < minima[w]:
                        findings.append({"kind":"retention","event":ix,"workload":w,"committed":durable[w],"minimum":minima[w]})
                for p,b in rec["bytes"].items():
                    usage[p] -= b
                rec["state"] = "deleted"
    for w in workloads:
        if durable[w] < minima[w]:
            findings.append({"kind":"final-retention","workload":w,"committed":durable[w],"minimum":minima[w]})
    leftovers = [{"workload":w,"generation":g,"state":rec["state"],"bytes_by_pool":rec["bytes"]} for (w,g),rec in gens.items() if rec["state"] in ("reserved","aborted")]
    return {"status":"HOLD" if findings else "PASS_MODEL", "events":len(events),
            "pools":{p:{"usable_bytes":limit[p],"peak_bytes":peak[p],"peak_event":peak_at[p],"peak_free_bytes":limit[p]-peak[p],"final_bytes":usage[p]} for p in pools},
            "committed_by_workload":durable,"unfinished_or_aborted_reservations":leftovers,"findings":findings}

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", help="JSON model")
    args = ap.parse_args(argv)
    try:
        result = audit(load_model(args.model))
        print(json.dumps(result,indent=2,sort_keys=True))
        return 1 if result["status"] == "HOLD" else 0
    except (ValueError, TypeError, OSError, RecursionError, UnicodeError) as exc:
        print(f"invalid input: {exc}",file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
