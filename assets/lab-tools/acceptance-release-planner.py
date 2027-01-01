#!/usr/bin/env python3
"""Offline dependency and evidence gate planner for staged HPC acceptance.

This checks declarations, not the evidence itself. Python 3.9+; no dependencies.
Distributed under the MIT License in this directory.
"""
import argparse
import json
import re
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def plan(register):
    if not isinstance(register, dict) or set(register) != {"gates"}:
        raise ValueError("register must contain only a gates list")
    gates = register["gates"]
    if not isinstance(gates, list) or not gates:
        raise ValueError("gates must be a nonempty list")
    by_id = {}
    fields = {"id", "purpose", "depends_on", "result", "evidence", "reviewed"}
    for gate in gates:
        if not isinstance(gate, dict) or set(gate) != fields:
            raise ValueError("each gate must have exactly these fields: " + ", ".join(sorted(fields)))
        gid = gate["id"]
        if not isinstance(gid, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", gid):
            raise ValueError("gate id must use lowercase ASCII letters, digits and hyphens")
        if gid in by_id:
            raise ValueError(f"duplicate gate: {gid}")
        if not isinstance(gate["purpose"], str) or not gate["purpose"].strip():
            raise ValueError(f"{gid}: missing purpose")
        deps = gate["depends_on"]
        if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
            raise ValueError(f"{gid}: depends_on must be a list of gate ids")
        if len(deps) != len(set(deps)):
            raise ValueError(f"{gid}: repeated dependency")
        if gate["result"] not in ("pass", "fail", "not_run"):
            raise ValueError(f"{gid}: invalid result")
        if not isinstance(gate["evidence"], str) or not isinstance(gate["reviewed"], bool):
            raise ValueError(f"{gid}: evidence must be a reference string and reviewed a boolean")
        if gate["result"] in ("pass", "fail") and not gate["evidence"].strip():
            raise ValueError(f"{gid}: pass/fail must name an evidence reference")
        if gate["result"] == "not_run" and (gate["reviewed"] or gate["evidence"].strip()):
            raise ValueError(f"{gid}: not_run requires blank evidence and reviewed=false")
        by_id[gid] = gate

    for gid, gate in by_id.items():
        for dep in gate["depends_on"]:
            if dep not in by_id:
                raise ValueError(f"{gid}: unknown dependency {dep}")

    # Kahn topological traversal. A stable order is useful for comparing successive registers.
    completed = {}
    remaining = set(by_id)
    while remaining:
        ready = sorted(gid for gid in remaining
                       if all(dep in completed for dep in by_id[gid]["depends_on"]))
        if not ready:
            raise ValueError("dependency cycle or self-dependency: " + ", ".join(sorted(remaining)))
        for gid in ready:
            gate = by_id[gid]
            direct = {}
            if gate["result"] == "fail":
                direct[gid] = "failed"
            elif gate["result"] == "not_run":
                direct[gid] = "not_run"
            elif not gate["reviewed"]:
                direct[gid] = "review_pending"
            blockers = dict(direct)
            for dep in gate["depends_on"]:
                blockers.update(completed[dep]["blockers"])
            completed[gid] = {
                "gate": gid,
                "declaration": gate["result"],
                "release_state": "ready" if not blockers else "hold",
                "direct_blockers": direct,
                "blockers": dict(sorted(blockers.items())),
            }
            remaining.remove(gid)
    rows = list(completed.values())
    return {
        "review_scope": "Declaration and dependency checks only; no verification of evidence or approval.",
        "ready": sum(row["release_state"] == "ready" for row in rows),
        "hold": sum(row["release_state"] == "hold" for row in rows),
        "gates": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path, help="JSON gate register; read locally")
    args = parser.parse_args()
    try:
        register = json.loads(args.register.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        result = plan(register)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Invalid register: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 1 if result["hold"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
