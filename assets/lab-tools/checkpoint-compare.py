#!/usr/bin/env python3
"""Compare matched checkpoint trials offline. Python 3.10+, standard library only."""

import argparse
import csv
from dataclasses import dataclass
import math
from pathlib import Path
import sys


FIELDS = (
    "pair_id", "condition", "profile_id", "payload_bytes", "expected_generation",
    "restored_generation", "status", "publish_ms", "restart_ms",
)
CONDITIONS = ("baseline", "mixed")


@dataclass(frozen=True)
class Trial:
    profile: str
    size: int
    generation_ok: bool
    publish_ms: float | None
    restart_ms: float | None


def positive_time(value: str) -> float:
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise ValueError("expected a finite positive duration in milliseconds")
    return result


def load_trials(path: Path) -> dict[str, dict[str, Trial]]:
    pairs: dict[str, dict[str, Trial]] = {}
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("CSV header must be: " + ",".join(FIELDS))
        for row in reader:
            try:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError("expected exactly nine fields")
                row = {key: value.strip() for key, value in row.items()}
                pair, condition = row["pair_id"], row["condition"]
                if condition not in CONDITIONS or not pair or not row["profile_id"]:
                    raise ValueError("missing pair/profile ID or unknown condition")
                size = int(row["payload_bytes"])
                if size <= 0 or not row["expected_generation"]:
                    raise ValueError("payload_bytes must be positive and expected generation present")
                status = row["status"]
                if status not in ("verified", "failed"):
                    raise ValueError("status must be verified or failed")
                observed = row["restored_generation"]
                if status == "verified" and not observed:
                    raise ValueError("verified record needs a restored generation")
                times = [
                    positive_time(row[key]) if row[key] or status == "verified" else None
                    for key in ("publish_ms", "restart_ms")
                ]
                group = pairs.setdefault(pair, {})
                if condition in group:
                    raise ValueError(f"duplicate condition for pair {pair}")
                group[condition] = Trial(
                    row["profile_id"], size,
                    status == "verified" and observed == row["expected_generation"],
                    *times,
                )
            except ValueError as error:
                raise ValueError(f"line {reader.line_num}: {error}") from error

    if not pairs:
        raise ValueError("no trials")
    for pair, group in pairs.items():
        if set(group) != set(CONDITIONS):
            raise ValueError(f"pair {pair}: baseline and mixed rows both required")
        baseline, mixed = (group[condition] for condition in CONDITIONS)
        if (baseline.profile, baseline.size) != (mixed.profile, mixed.size):
            raise ValueError(f"pair {pair}: profile_id and payload_bytes must match")
    profiles = {(group["baseline"].profile, group["baseline"].size) for group in pairs.values()}
    if len(profiles) != 1:
        raise ValueError("use one profile_id and payload_bytes per file")
    return pairs


def p95(values: list[float]) -> float:
    """Nearest rank. Caller supplies one finite positive value per complete trial."""
    return sorted(values)[(95 * len(values) + 99) // 100 - 1]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check mixed-load checkpoint publication and restart against matched baseline trials."
    )
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--publish-p95-ms", type=positive_time, required=True)
    parser.add_argument("--restart-p95-ms", type=positive_time, required=True)
    parser.add_argument("--min-pairs", type=int, default=20)
    opts = parser.parse_args()
    if opts.min_pairs < 1:
        parser.error("--min-pairs must be positive")
    try:
        pairs = load_trials(opts.csv_path)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2

    valid = {
        pair: group for pair, group in pairs.items()
        if all(trial.generation_ok for trial in group.values())
    }
    invalid_count = len(pairs) - len(valid)
    enough = len(valid) >= opts.min_pairs
    print(f"Pairs recorded: {len(pairs)}; verified in both conditions: {len(valid)}")
    if invalid_count:
        rejected = sorted(pairs.keys() - valid.keys())
        print(f"FAIL: generation mismatch or failed run in {invalid_count} pair(s)")
        print("Affected pairs (up to 10): " + ", ".join(rejected[:10]))
    if not enough:
        print(f"FAIL: need at least {opts.min_pairs} verified pairs")

    tails_pass = True
    if valid:
        print("Nearest-rank p95 across the same verified pairs, in ms")
        print("Phase         Baseline      Mixed      Delta      Limit  Status")
        for label, duration, limit in (
            ("Publication", "publish_ms", opts.publish_p95_ms),
            ("Restart", "restart_ms", opts.restart_p95_ms),
        ):
            baseline, mixed = (
                p95([getattr(group[condition], duration) for group in valid.values()])
                for condition in CONDITIONS
            )
            passed = mixed <= limit
            tails_pass = tails_pass and passed
            print(
                f"{label:11} {baseline:10.3f} {mixed:10.3f} "
                f"{mixed - baseline:+10.3f} {limit:10.3f}  {'PASS' if passed else 'FAIL'}"
            )
    accepted = enough and not invalid_count and tails_pass
    print(f"Overall: {'PASS' if accepted else 'FAIL'}")
    return 0 if accepted else 1


if __name__ == "__main__":
    sys.exit(main())
