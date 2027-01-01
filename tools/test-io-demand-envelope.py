#!/usr/bin/env python3
"""Local known-answer and adversarial tests for the I/O envelope tool."""
import copy
import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "assets/lab-tools/io-demand-envelope.py"
FIXTURE = ROOT / "assets/lab-tools/io-demand-fixture.json"
spec = importlib.util.spec_from_file_location("envelope", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Checks(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text())

    def test_known_answer(self):
        report = mod.audit(self.data)
        self.assertEqual(report["status"], "HOLD_CAP")
        self.assertEqual(report["peak"]["write_bytes"]["simultaneous_peak_count"], 18000)
        self.assertEqual(report["peak"]["write_bytes"]["independent_peak_sum_count"], 21000)
        self.assertEqual(report["peak"]["write_bytes"]["simultaneous_peak_per_second_exact"], "72000")
        self.assertEqual(report["violations"], [
            {"metric": "write_bytes", "window": 1, "count": 18000},
            {"metric": "metadata_ops", "window": 1, "count": 55},
        ])

    def test_missing_is_not_zero(self):
        self.data["rows"].pop()
        report = mod.audit(self.data)
        self.assertEqual(report["status"], "HOLD_INCOMPLETE")
        self.assertEqual(report["missing_cells"], [("solver-b", 2)])
        self.assertIsNone(report["peak"])

    def test_exact_threshold_and_fraction(self):
        self.data["caps_per_second"].update(write_bytes=72000, metadata_ops=220)
        self.assertEqual(mod.audit(self.data)["status"], "PASS_DECLARED_GRID")
        self.data["window_ms"] = 333
        self.assertEqual(mod.audit(self.data)["peak"]["write_bytes"]["simultaneous_peak_per_second_exact"],
                         str(Fraction(18_000_000, 333)))

    def test_invalid(self):
        for field, bad in [("read_bytes", -1), ("write_bytes", True), ("metadata_ops", 2.2),
                           ("source", "other"), ("window", 3), ("cohort", "unknown")]:
            with self.subTest(field=field):
                data = copy.deepcopy(self.data)
                data["rows"][0][field] = bad
                with self.assertRaises(ValueError):
                    mod.audit(data)
        self.data["rows"].append(self.data["rows"][0])
        with self.assertRaises(ValueError):
            mod.audit(self.data)

    def test_cli(self):
        self.assertEqual(subprocess.run([sys.executable, str(SCRIPT), str(FIXTURE)],
                                       capture_output=True).returncode, 1)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "input.json"
            p.write_text('{"cohort":"a","cohort":"b"}')
            self.assertEqual(subprocess.run([sys.executable, str(SCRIPT), str(p)],
                                           capture_output=True).returncode, 2)
            self.data["caps_per_second"].update(write_bytes=72000, metadata_ops=220)
            p.write_text(json.dumps(self.data))
            self.assertEqual(subprocess.run([sys.executable, str(SCRIPT), str(p)],
                                           capture_output=True).returncode, 0)

    def test_seeded_oracle(self):
        rng = random.Random(501)
        for _ in range(500):
            data = copy.deepcopy(self.data)
            data["window_ms"] = rng.randint(1, 5000)
            for row in data["rows"]:
                for metric in mod.METRICS:
                    row[metric] = rng.randint(0, 20000)
            rng.shuffle(data["rows"])
            report = mod.audit(data)
            expected_violations = set()
            for metric in mod.METRICS:
                grid = {w: sum(row[metric] for row in data["rows"] if row["window"] == w)
                        for w in range(data["window_count"])}
                maximum = max(grid.values())
                expected_rate = Fraction(maximum, 1) / Fraction(data["window_ms"], 1000)
                self.assertEqual(Fraction(report["peak"][metric]["simultaneous_peak_per_second_exact"]),
                                 expected_rate)
                self.assertEqual(report["peak"][metric]["simultaneous_peak_windows"],
                                 [w for w in grid if grid[w] == maximum])
                for w, count in grid.items():
                    if Fraction(count, 1) / Fraction(data["window_ms"], 1000) > data["caps_per_second"][metric]:
                        expected_violations.add((metric, w, count))
            actual = {(r["metric"], r["window"], r["count"]) for r in report["violations"]}
            self.assertEqual(actual, expected_violations)
            self.assertEqual(report["status"], "HOLD_CAP" if actual else "PASS_DECLARED_GRID")


if __name__ == "__main__":
    unittest.main(verbosity=2)
