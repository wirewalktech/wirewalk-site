#!/usr/bin/env python3
"""Offline paired runtime margin gate. MIT; no network or system mutations."""
import argparse
import csv
import json
import math
import re
import sys
from fractions import Fraction

FIELDS = ("block_id", "order", "baseline_seconds", "candidate_seconds",
          "baseline_valid", "candidate_valid")
MAX_BLOCKS = 512
DECIMAL = re.compile(r"[0-9]{1,12}(?:\.[0-9]{1,8})?\Z")


def number(text, field, positive=False):
    if not isinstance(text, str) or not DECIMAL.fullmatch(text):
        raise ValueError(f"{field}: expected finite nonnegative decimal, up to 12 integer and 8 fractional digits")
    value = Fraction(text)
    if positive and value <= 0:
        raise ValueError(f"{field}: must be positive")
    return value


def tail(n, k):
    """Exact upper binomial tail at p=1/2, inclusive."""
    if not (0 <= k <= n <= MAX_BLOCKS):
        raise ValueError("invalid binomial count")
    return Fraction(sum(math.comb(n, j) for j in range(k, n + 1)), 2**n)


def fraction_json(p):
    return {"fraction": str(p), "decimal_approx": f"{float(p):.8g}"}


def evaluate(rows, planned, margin_pct, alpha_pct):
    if type(planned) is not int or not 1 <= planned <= MAX_BLOCKS:
        raise ValueError("planned blocks must be 1..512")
    margin = number(margin_pct, "maximum slowdown percent")
    alpha = number(alpha_pct, "alpha percent", True) / 100
    if margin > 1000 or alpha > Fraction(1, 10):
        raise ValueError("margin must be <=1000%; alpha must be >0 and <=10%")
    threshold = 1 + margin / 100
    seen, failed = set(), []
    below = above = tied = 0
    for row in rows:
        if len(seen) >= MAX_BLOCKS:
            raise ValueError("too many blocks")
        if set(row) != set(FIELDS) or any(not isinstance(row[k], str) for k in FIELDS):
            raise ValueError("malformed row")
        label = row["block_id"]
        if not label.strip() or label != label.strip() or label in seen or len(label) > 128:
            raise ValueError("empty, duplicate or malformed block ID")
        seen.add(label)
        if row["order"] not in ("AB", "BA"):
            raise ValueError(f"{label}: order must be AB or BA")
        if any(row[k] not in ("true", "false") for k in FIELDS[-2:]):
            raise ValueError(f"{label}: validity must be true or false")
        if any(row[k] == "false" for k in FIELDS[-2:]):
            # Failed runs may have a missing elapsed time. Supplied times must still parse.
            for k, valid in zip(FIELDS[2:4], FIELDS[4:6]):
                if row[k] or row[valid] == "true":
                    number(row[k], f"{label}.{k}", True)
            failed.append(label)
            continue
        a = number(row["baseline_seconds"], f"{label}.baseline_seconds", True)
        b = number(row["candidate_seconds"], f"{label}.candidate_seconds", True)
        cmp = b - threshold * a
        below += cmp < 0
        above += cmp > 0
        tied += cmp == 0
    n = len(seen)
    if n > planned:
        raise ValueError("more rows than the predeclared block count")
    result = {"planned_blocks": planned, "recorded_blocks": n,
              "threshold_candidate_over_baseline": str(threshold),
              "family_alpha": fraction_json(alpha),
              "directional_alpha": fraction_json(alpha/2),
              "failed_blocks": failed, "blocks_below_margin": below,
              "blocks_above_margin": above, "blocks_at_margin": tied,
              "decision": "HOLD"}
    if failed or n != planned:
        result["reason"] = "failed or incomplete predeclared campaign; no statistical decision"
        return result
    p_below, p_above = tail(n, below), tail(n, above)
    result.update(p_below=fraction_json(p_below), p_above=fraction_json(p_above))
    # Each direction spends alpha/2. Ties count in n but not as favorable signs.
    if p_below <= alpha/2:
        result.update(decision="PASS_MARGIN", reason="evidence of a majority of comparable blocks below the slowdown limit")
    elif p_above <= alpha/2:
        result.update(decision="REGRESSION", reason="evidence of a majority of comparable blocks above the slowdown limit")
    else:
        result["reason"] = "insufficient directional evidence; no equivalence or regression certificate"
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv_file")
    p.add_argument("--planned-blocks", type=int, required=True)
    p.add_argument("--max-slowdown-pct", required=True)
    p.add_argument("--alpha-pct", required=True)
    args = p.parse_args()
    try:
        with open(args.csv_file, newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream, strict=True)
            if reader.fieldnames != list(FIELDS):
                raise ValueError("CSV header or order differs from required schema")
            result = evaluate(reader, args.planned_blocks, args.max_slowdown_pct, args.alpha_pct)
        print(json.dumps(result, indent=2))
        return 0 if result["decision"] == "PASS_MARGIN" else 1
    except (OSError, UnicodeError, ValueError, csv.Error) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
