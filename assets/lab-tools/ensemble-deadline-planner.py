#!/usr/bin/env python3
"""Plan homogeneous independent HPC solver tasks in fixed waves; no cluster access."""
import argparse
import json
from pathlib import Path
import sys

KEYS = {
    "members", "extra_attempts", "nodes", "cores_per_node", "memory_gib_per_node",
    "gpus_per_node", "cores_per_attempt", "memory_gib_per_attempt",
    "gpus_per_attempt", "license_units_available", "license_units_per_attempt",
    "concurrency_cap", "attempt_seconds", "wave_overhead_seconds",
    "fixed_overhead_seconds", "deadline_seconds",
}
POSITIVE = {
    "members", "nodes", "cores_per_node", "memory_gib_per_node",
    "cores_per_attempt", "memory_gib_per_attempt", "concurrency_cap",
    "attempt_seconds", "deadline_seconds",
}


def plan(data):
    if not isinstance(data, dict) or set(data) != KEYS:
        raise ValueError("expected exactly the documented fixture fields")
    if any(type(v) is not int or v < (1 if k in POSITIVE else 0)
           or v > 10**12 for k, v in data.items()):
        raise ValueError("fields must be nonnegative bounded integers (positive where required)")
    x = data
    packing = {
        "cores": x["cores_per_node"] // x["cores_per_attempt"],
        "memory": x["memory_gib_per_node"] // x["memory_gib_per_attempt"],
    }
    if x["gpus_per_attempt"]:
        packing["gpus"] = x["gpus_per_node"] // x["gpus_per_attempt"]
    slots_per_node = min(packing.values())
    limits = {
        "node_packing": slots_per_node * x["nodes"],
        "concurrency_cap": x["concurrency_cap"],
    }
    if x["license_units_per_attempt"]:
        limits["license_units"] = x["license_units_available"] // x["license_units_per_attempt"]
    slots = min(limits.values())
    attempts = x["members"] + x["extra_attempts"]
    result = {
        "model": "homogeneous-single-node-fixed-waves-v1",
        "attempts_budgeted": attempts,
        "slots_per_node": slots_per_node,
        "per_node_limits": packing,
        "pool_limits": limits,
        "concurrent_slots": slots,
        "limiting_pool_constraints": sorted(k for k, v in limits.items() if v == slots),
    }
    wave_seconds = x["attempt_seconds"] + x["wave_overhead_seconds"]
    available_seconds = max(0, x["deadline_seconds"] - x["fixed_overhead_seconds"])
    if not slots:
        result.update({"waves": None, "planned_finish_seconds": None,
                       "max_attempts_in_window": 0, "slack_seconds": None,
                       "decision": "hold-no-slot"})
        return result
    waves = (attempts + slots - 1) // slots
    finish = x["fixed_overhead_seconds"] + waves * wave_seconds
    result.update({
        "waves": waves,
        "planned_finish_seconds": finish,
        "max_attempts_in_window": slots * (available_seconds // wave_seconds),
        "slack_seconds": x["deadline_seconds"] - finish,
        "attempt_core_seconds_budget": attempts * x["cores_per_attempt"] * x["attempt_seconds"],
        "attempt_gpu_seconds_budget": attempts * x["gpus_per_attempt"] * x["attempt_seconds"],
        "decision": "fits-model" if finish <= x["deadline_seconds"] else "hold-deadline",
    })
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario", type=Path)
    args = p.parse_args()
    try:
        # Refuse duplicate JSON keys so a reviewed input cannot hide an override.
        def unique(pairs):
            d = {}
            for k, v in pairs:
                if k in d:
                    raise ValueError("duplicate JSON field")
                d[k] = v
            return d
        result = plan(json.loads(args.scenario.read_text(encoding="utf-8"),
                                 object_pairs_hook=unique))
    except (OSError, ValueError) as err:
        print(f"Invalid input: {err}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["decision"] == "fits-model" else 1


if __name__ == "__main__":
    sys.exit(main())
