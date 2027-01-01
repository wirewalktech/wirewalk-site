#!/usr/bin/env python3
"""Deterministic local checks; all registers are synthetic."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "assets" / "lab-tools"
SPEC = importlib.util.spec_from_file_location("planner", ROOT / "acceptance-release-planner.py")
planner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(planner)
FIXTURE = json.loads((ROOT / "acceptance-release-planner-fixture.json").read_text())


class PlannerTest(unittest.TestCase):
    def test_fixture(self):
        report = planner.plan(FIXTURE)
        self.assertEqual((report["ready"], report["hold"]), (1, 4))
        rows = {row["gate"]: row for row in report["gates"]}
        self.assertEqual(rows["handover"]["blockers"], {
            "distributed-solver": "not_run", "fabric-paths": "failed",
            "handover": "not_run", "storage-restart": "review_pending"
        })

    def test_pass_after_review_and_evidence(self):
        register = copy.deepcopy(FIXTURE)
        for gate in register["gates"]:
            # Declare a synthetic reviewed pass for every gate.
            gate.update(result="pass", evidence="fixture", reviewed=True)
        result = planner.plan(register)
        self.assertEqual((result["ready"], result["hold"]), (5, 0))

    def test_pass_does_not_override_failed_predecessor(self):
        register = copy.deepcopy(FIXTURE)
        register["gates"][3].update(result="pass", evidence="fixture", reviewed=True)
        row = next(r for r in planner.plan(register)["gates"] if r["gate"] == "distributed-solver")
        self.assertEqual(row["release_state"], "hold")
        self.assertEqual(row["blockers"], {"fabric-paths": "failed", "storage-restart": "review_pending"})

    def test_cycle(self):
        register = copy.deepcopy(FIXTURE)
        register["gates"][0]["depends_on"] = ["handover"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            planner.plan(register)

    def test_unknown_dep(self):
        register = copy.deepcopy(FIXTURE)
        register["gates"][0]["depends_on"] = ["unknown"]
        with self.assertRaisesRegex(ValueError, "unknown dependency"):
            planner.plan(register)

    def test_missing_evidence(self):
        register = copy.deepcopy(FIXTURE)
        register["gates"][0]["evidence"] = ""
        with self.assertRaisesRegex(ValueError, "evidence reference"):
            planner.plan(register)

    def test_invalid_unrun(self):
        register = copy.deepcopy(FIXTURE)
        register["gates"][3]["reviewed"] = True
        with self.assertRaisesRegex(ValueError, "not_run requires"):
            planner.plan(register)

    def test_duplicate_ids(self):
        register = copy.deepcopy(FIXTURE)
        register["gates"].append(copy.deepcopy(register["gates"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate gate"):
            planner.plan(register)

    def test_deterministic_order(self):
        reordered = {"gates": list(reversed(FIXTURE["gates"]))}
        self.assertEqual(planner.plan(FIXTURE), planner.plan(reordered))


if __name__ == "__main__":
    unittest.main()
