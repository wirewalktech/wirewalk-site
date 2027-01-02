#!/usr/bin/env python3
import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "assets/lab-tools/clock-interval-audit.py"
FIXTURE = PROGRAM.with_name("clock-interval-fixture.json")
spec = importlib.util.spec_from_file_location("clock_interval", PROGRAM)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Tests(unittest.TestCase):
    def test_fixture(self):
        result = mod.audit(json.loads(FIXTURE.read_text()))
        self.assertEqual(result["status"], "hold")
        self.assertEqual(result["counts"], {"pass": 1, "fail": 1, "indeterminate": 2})
        expected = [(3350, 4350, "pass"), (4450, 5450, "indeterminate"),
                    (7350, 8350, "fail"), (-550, 450, "indeterminate")]
        self.assertEqual([(x["elapsed_low_ns"], x["elapsed_high_ns"], x["status"])
                          for x in result["checks"]], expected)

    def test_exact_acceptance_boundaries(self):
        d = json.loads(FIXTURE.read_text())
        for e in d["events"]:
            e.update(offset_low_ns=0, offset_high_ns=0, capture_uncertainty_ns=0)
        d["checks"] = [dict(id="boundary", start="send", end="recv-fast",
                            minimum_ns=4000, maximum_ns=4000)]
        self.assertEqual(mod.audit(d)["status"], "eligible_for_review")

    def test_invalid(self):
        original = json.loads(FIXTURE.read_text())
        changes = [
            lambda d: d["events"][0].update(offset_low_ns=800),
            lambda d: d["events"][0].update(capture_uncertainty_ns=-1),
            lambda d: d["events"][0].update(reported_ns=True),
            lambda d: d["events"][0].update(reported_ns=mod.MAX_MAGNITUDE+1),
            lambda d: d["events"][1].update(id="send"),
            lambda d: d["checks"][0].update(end="missing"),
            lambda d: d["checks"][0].update(end="send"),
            lambda d: d["checks"][1].update(id="fast"),
            lambda d: d["checks"][0].update(minimum_ns=5001),
            lambda d: d.update(unexpected=True),
        ]
        for change in changes:
            d = json.loads(json.dumps(original))
            change(d)
            with self.assertRaises(ValueError):
                mod.audit(d)

    def test_random_oracle(self):
        rng = random.Random(778204)
        for _ in range(1000):
            rows, possible = [], []
            for label in ("a", "b"):
                t, lo = rng.randint(-5, 5), rng.randint(-5, 5)
                hi, u = lo+rng.randrange(5), rng.randrange(4)
                rows.append(dict(id=label, clock=label, calibration="c", reported_ns=t,
                                 offset_low_ns=lo, offset_high_ns=hi, capture_uncertainty_ns=u))
                possible.append({t+o+e for o in range(lo,hi+1) for e in range(-u,u+1)})
            a, b = possible
            deltas = {y-x for x in a for y in b}
            lower, upper = rng.randrange(6), rng.randrange(6,12)
            approved = {v for v in deltas if lower <= v <= upper}
            expected = "pass" if approved == deltas else "fail" if not approved else "indeterminate"
            d = dict(revision="r", reference="anchor", events=rows,
                     checks=[dict(id="c", start="a", end="b", minimum_ns=lower, maximum_ns=upper)])
            result = mod.audit(d)["checks"][0]
            self.assertEqual((result["elapsed_low_ns"], result["elapsed_high_ns"], result["status"]),
                             (min(deltas), max(deltas), expected))

    def test_cli(self):
        c = subprocess.run([sys.executable, PROGRAM, FIXTURE], capture_output=True, text=True)
        self.assertEqual(c.returncode, 1)
        self.assertEqual(c.stderr, "")
        self.assertEqual(json.loads(c.stdout)["status"], "hold")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.json"
            for raw in ('{"revision":"a","revision":"b"}', "["*10000, " "*(mod.LIMIT+1)):
                p.write_text(raw)
                c = subprocess.run([sys.executable, PROGRAM, p], capture_output=True, text=True)
                self.assertEqual(c.returncode, 2)
                self.assertFalse(c.stdout)
            d = json.loads(FIXTURE.read_text())
            d["checks"] = d["checks"][:1]
            p.write_text(json.dumps(d))
            c = subprocess.run([sys.executable, PROGRAM, p], capture_output=True, text=True)
            self.assertEqual(c.returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
