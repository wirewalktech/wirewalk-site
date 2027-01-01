#!/usr/bin/env python3
"""Offline exact-roster acceptance screen. MIT; see LICENSE.txt."""
import argparse
import json
import sys


class Invalid(ValueError):
    pass


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid("duplicate JSON key: " + key)
        result[key] = value
    return result


def require_record(value, keys, where):
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise Invalid(f"{where}: incorrect fields")


def string(value, where):
    if not isinstance(value, str) or not value.strip() or value.strip() != value:
        raise Invalid(f"{where}: expected nonempty trimmed string")
    return value


def rows(value, where):
    if not isinstance(value, list):
        raise Invalid(f"{where}: expected array")
    return value


SCOPE = ("workload", "cohort", "scenario", "revision")


def scope(row):
    return tuple(string(row[k], k) for k in SCOPE)


def audit(data):
    require_record(data, "schema campaign cells observations", "manifest")
    if data["schema"] != "wirewalk-scope-coverage-v1":
        raise Invalid("unsupported schema")
    campaign = string(data["campaign"], "campaign")
    roster, identities, declared = {}, set(), {}
    for cell in rows(data["cells"], "cells"):
        require_record(cell, "cell_id workload cohort scenario revision required_runs", "cell")
        cid = string(cell["cell_id"], "cell_id")
        key = scope(cell)
        if cid in roster or key in identities:
            raise Invalid(f"duplicate cell: {cid}")
        identities.add(key)
        expected = rows(cell["required_runs"], "required_runs")
        if not expected:
            raise Invalid(f"empty run roster: {cid}")
        roster[cid] = []
        for run in expected:
            rid = string(run, "run_id")
            if rid in declared:
                raise Invalid(f"duplicate planned run: {rid}")
            declared[rid] = (cid, key)
            roster[cid].append(rid)
    if not roster:
        raise Invalid("empty cell roster")
    outcomes = {}
    for obs in rows(data["observations"], "observations"):
        require_record(obs, "run_id cell_id workload cohort scenario revision status review evidence", "observation")
        rid = string(obs["run_id"], "run_id")
        if rid not in declared or rid in outcomes:
            raise Invalid(f"unexpected or duplicate observation: {rid}")
        if declared[rid] != (string(obs["cell_id"], "cell_id"), scope(obs)):
            raise Invalid(f"scope differs from planned run: {rid}")
        status = obs["status"]
        review = obs["review"]
        if status not in ("pass", "fail", "invalid", "withheld") or review not in ("approved", "pending", "rejected"):
            raise Invalid(f"unknown status or review: {rid}")
        string(obs["evidence"], "evidence")
        outcomes[rid] = "accepted" if status == "pass" and review == "approved" else f"{status}/{review}"
    results = {}
    for cid, expected in roster.items():
        accepted = sum(outcomes.get(rid) == "accepted" for rid in expected)
        blockers = {rid: outcomes.get(rid, "missing") for rid in expected if outcomes.get(rid) != "accepted"}
        results[cid] = {"required": len(expected), "accepted": accepted, "blockers": blockers}
    release = all(not row["blockers"] for row in results.values())
    return {"schema": data["schema"], "campaign": campaign, "decision": "PASS" if release else "HOLD",
            "required_runs": len(declared), "accepted_runs": sum(row["accepted"] for row in results.values()), "cells": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="local JSON manifest")
    args = parser.parse_args()
    try:
        with open(args.manifest, encoding="utf-8") as stream:
            data = json.load(stream, object_pairs_hook=unique_keys)
        result = audit(data)
    except (OSError, ValueError, TypeError) as exc:
        print(f"input rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["decision"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
