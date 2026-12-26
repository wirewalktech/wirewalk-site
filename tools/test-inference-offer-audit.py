#!/usr/bin/env python3
"""Regression tests for the inference cohort checker with a synthetic fixture."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ASSETS = Path(__file__).resolve().parents[1] / "assets/lab-tools"
SCRIPT = ASSETS / "inference-offer-audit.py"
TRACE = ASSETS / "inference-offered-trace.csv"
RESULTS = ASSETS / "inference-results-fixture.csv"
BASE_ARGS = ["--observe-ms", "2400", "--slo", "interactive=120,50,600,80",
             "--slo", "batch=350,80,1500,66"]


class AuditTest(unittest.TestCase):
    def run_audit(self, transform=None, args=None):
        with tempfile.TemporaryDirectory() as d:
            result = Path(d) / "result.csv"
            with RESULTS.open(newline="") as f:
                rows = list(csv.reader(f))
            if transform:
                transform(rows)
            with result.open("w", newline="") as f:
                csv.writer(f).writerows(rows)
            return subprocess.run([sys.executable, str(SCRIPT), str(TRACE), str(result),
                                   *(BASE_ARGS if args is None else args)],
                                  capture_output=True, text=True, check=False)

    def assert_invalid(self, transform, fragment):
        p = self.run_audit(transform)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn(fragment, p.stderr)

    def test_class_gate_breaks_aggregate_tie(self):
        p = self.run_audit()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("balanced: accepted=6/8 goodput_rps=2.500 PASS", p.stdout)
        self.assertIn("batch-optimized: accepted=6/8 goodput_rps=2.500 FAIL", p.stdout)
        self.assertIn("qualified_rank=balanced", p.stdout)

    def test_missing(self):
        self.assert_invalid(lambda r: r.pop(), "missing 1 offered requests")

    def test_duplicate(self):
        self.assert_invalid(lambda r: r.append(r[-1]), "duplicate request")

    def test_unscheduled(self):
        self.assert_invalid(lambda r: r[-1].__setitem__(1, "other"), "unexpected request")

    def test_time_order(self):
        self.assert_invalid(lambda r: r[1].__setitem__(4, "9"), "invalid time order")

    def test_time_horizon(self):
        self.assert_invalid(lambda r: r[1].__setitem__(5, "2401"), "invalid time order")

    def test_success_requires_tokens(self):
        self.assert_invalid(lambda r: r[1].__setitem__(6, "0"), "success requires all timings")

    def test_failure_must_fail_quality(self):
        self.assert_invalid(lambda r: r[5].__setitem__(7, "true"), "failed request cannot pass quality")

    def test_status(self):
        self.assert_invalid(lambda r: r[1].__setitem__(2, "maybe"), "invalid status")

    def test_dropped_counted(self):
        def change(r):
            r[5] = ["balanced", "i5", "dropped", "", "", "", "", "false"]
        p = self.run_audit(change)
        self.assertEqual(p.returncode, 0)
        self.assertIn("failed_gate_counts=dropped:1,quality:1", p.stdout)

    def test_unfinished_counted(self):
        def change(r):
            r[5] = ["balanced", "i5", "unfinished", "805", "", "", "", "false"]
        p = self.run_audit(change)
        self.assertEqual(p.returncode, 0)
        self.assertIn("failed_gate_counts=quality:1,unfinished:1", p.stdout)

    def test_observation_window_cannot_hide_deadlines(self):
        p = self.run_audit(args=["--observe-ms", "2300", "--slo",
                                "interactive=120,50,600,80", "--slo", "batch=350,80,1500,66"])
        self.assertEqual(p.returncode, 2)
        self.assertIn("deadline exceeds common observation horizon", p.stderr)

    def test_no_candidate(self):
        p = self.run_audit(args=["--observe-ms", "2400", "--slo",
                                "interactive=120,50,600,100", "--slo", "batch=350,80,1500,100"])
        self.assertEqual(p.returncode, 1)
        self.assertIn("qualified_rank=none", p.stdout)
        self.assertIn("SCREEN FAIL", p.stdout)


if __name__ == "__main__":
    unittest.main()
