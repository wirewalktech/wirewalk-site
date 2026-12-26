#!/usr/bin/env python3
"""Audit a fixed, privacy-safe inference arrival cohort; no network I/O."""
import argparse
import csv
from collections import Counter
from pathlib import Path
import re
import sys

TRACE = ("request_id", "class", "arrival_ms")
RESULT = ("configuration", "request_id", "status", "send_ms",
          "first_output_ms", "done_ms", "output_tokens", "quality_pass")
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}\Z")
STATES = {"ok", "error", "timeout", "rejected", "dropped", "unfinished"}


def ident(value, name):
    if not IDENT.fullmatch(value):
        raise ValueError(f"invalid {name}: {value!r}")
    return value


def integer(value, name, optional=False):
    if value == "" and optional:
        return None
    if not re.fullmatch(r"[0-9]{1,15}", value):
        raise ValueError(f"invalid {name}: {value!r}")
    return int(value)


def read_rows(path, header):
    with Path(path).open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        if next(reader, None) != list(header):
            raise ValueError(f"{path.name if isinstance(path, Path) else path}: unexpected header")
        for line, row in enumerate(reader, 2):
            if len(row) != len(header):
                raise ValueError(f"line {line}: wrong column count")
            yield dict(zip(header, row))


def parse_slos(args):
    slos = {}
    for spec in args:
        if "=" not in spec:
            raise ValueError("SLO must be class=first_ms,decode_ms,e2el_ms,min_accept_pct")
        key, raw = spec.split("=", 1)
        ident(key, "class")
        parts = raw.split(",")
        if key in slos or len(parts) != 4:
            raise ValueError(f"duplicate or malformed SLO {key}")
        first, decode, end, pct = [integer(v, "SLO") for v in parts]
        if not (0 < first <= end and decode > 0 and 1 <= pct <= 100):
            raise ValueError(f"invalid SLO limits for {key}")
        slos[key] = first, decode, end, pct
    return slos


def read_trace(path, slos, observe_ms):
    trace = {}
    for row in read_rows(path, TRACE):
        key, klass = ident(row["request_id"], "request ID"), ident(row["class"], "class")
        if key in trace or klass not in slos:
            raise ValueError(f"duplicate request or missing SLO: {key}")
        at = integer(row["arrival_ms"], "arrival_ms")
        if at + slos[klass][2] > observe_ms:
            raise ValueError(f"{key}: deadline exceeds common observation horizon")
        trace[key] = (klass, at)
    if not trace or {x[0] for x in trace.values()} != set(slos):
        raise ValueError("trace and SLO classes must match and trace cannot be empty")
    return trace


def read_results(path, trace, observe_ms):
    configs = {}
    for row in read_rows(path, RESULT):
        config = ident(row["configuration"], "configuration")
        request = ident(row["request_id"], "request ID")
        if request not in trace:
            raise ValueError(f"{config}: unexpected request {request}")
        bucket = configs.setdefault(config, {})
        if request in bucket:
            raise ValueError(f"{config}: duplicate request {request}")
        status = row["status"]
        if status not in STATES or row["quality_pass"] not in {"true", "false"}:
            raise ValueError(f"{config}/{request}: invalid status or quality")
        sent, first, done = [integer(row[k], k, True)
                             for k in ("send_ms", "first_output_ms", "done_ms")]
        tokens = integer(row["output_tokens"], "output_tokens", optional=True)
        # Require the actual send and finish timestamps when meaningful; the
        # collector can omit token timing on failed streams, never on a success.
        at = trace[request][1]
        timeline = [at] + [v for v in (sent, first, done) if v is not None]
        if timeline != sorted(timeline) or timeline[-1] > observe_ms:
            raise ValueError(f"{config}/{request}: invalid time order or horizon")
        if first is not None and sent is None:
            raise ValueError(f"{config}/{request}: output precedes submission")
        if status == "ok":
            if None in (sent, first, done, tokens) or tokens < 1:
                raise ValueError(f"{config}/{request}: success requires all timings and token count")
        else:
            if row["quality_pass"] != "false":
                raise ValueError(f"{config}/{request}: failed request cannot pass quality")
            if status == "dropped":
                if any(v is not None for v in (sent, first, done, tokens)):
                    raise ValueError(f"{config}/{request}: dropped means never sent")
            elif status == "unfinished":
                if sent is None or done is not None:
                    raise ValueError(f"{config}/{request}: unfinished requires send and no finish")
            elif sent is None or done is None:
                raise ValueError(f"{config}/{request}: terminal failure requires send and finish")
            if tokens is not None and tokens > 0 and first is None:
                raise ValueError(f"{config}/{request}: token count lacks first output")
        bucket[request] = (status, sent, first, done, tokens, row["quality_pass"] == "true")
    if len(configs) < 2:
        raise ValueError("comparison requires at least two configurations")
    for config, bucket in configs.items():
        missing = set(trace) - set(bucket)
        if missing:
            raise ValueError(f"{config}: missing {len(missing)} offered requests; record explicit outcomes")
    return configs


def audit(trace, configs, slos, observe_ms):
    qualified = []
    print(f"observation_ms={observe_ms} offered_per_config={len(trace)}")
    for config, bucket in sorted(configs.items()):
        offered = Counter(k for k, _ in trace.values())
        accepted, reasons = Counter(), Counter()
        for request, (klass, at) in trace.items():
            status, sent, first, done, tokens, quality = bucket[request]
            if status != "ok":
                reasons[status] += 1
                continue
            lim_first, lim_decode, lim_done, _ = slos[klass]
            failures = []
            if not quality:
                failures.append("quality")
            if first - at > lim_first:
                failures.append("first")
            if tokens > 1 and done - first > lim_decode * (tokens - 1):
                failures.append("decode")
            if done - at > lim_done:
                failures.append("e2el")
            if failures:
                reasons.update(failures)
            else:
                accepted[klass] += 1
        total = sum(accepted.values())
        eligible = all(100 * accepted[k] >= slos[k][3] * n for k, n in offered.items())
        if eligible:
            qualified.append((total, config))
        print(f"{config}: accepted={total}/{len(trace)} "
              f"goodput_rps={1000*total/observe_ms:.3f} {'PASS' if eligible else 'FAIL'}")
        for k, n in sorted(offered.items()):
            enough = 100 * accepted[k] >= slos[k][3] * n
            print(f"  {k}: {accepted[k]}/{n} target={slos[k][3]}% {'PASS' if enough else 'FAIL'}")
        print("  failed_gate_counts=" + (",".join(f"{k}:{n}" for k, n in sorted(reasons.items())) or "none"))
    print("qualified_rank=" + (",".join(config for _, config in sorted(qualified, key=lambda x: (-x[0], x[1]))) or "none"))
    print("SCREEN " + ("PASS" if qualified else "FAIL"))
    return 0 if qualified else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--observe-ms", required=True, type=int)
    parser.add_argument("--slo", required=True, action="append",
                        help="class=first_ms,decode_ms,e2el_ms,min_accept_pct (repeatable)")
    args = parser.parse_args(argv)
    try:
        if not 0 < args.observe_ms < 10**15:
            raise ValueError("observation horizon must be positive and below 10^15 ms")
        slos = parse_slos(args.slo)
        trace = read_trace(args.trace, slos, args.observe_ms)
        configs = read_results(args.results, trace, args.observe_ms)
        return audit(trace, configs, slos, args.observe_ms)
    except (OSError, ValueError, csv.Error) as error:
        print(f"INVALID: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
