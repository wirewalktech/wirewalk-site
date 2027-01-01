import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

base = Path(__file__).resolve().parents[1] / "assets/lab-tools"
script = base / "ensemble-deadline-planner.py"
spec = importlib.util.spec_from_file_location("ensemble", script)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
fixture = json.loads((base / "ensemble-deadline-fixture.json").read_text())


class ModelTests(unittest.TestCase):
    def run_model(self, **changes):
        return m.plan(dict(fixture, **changes))

    def test_known_case(self):
        x = self.run_model()
        self.assertEqual((3, 12, 5, 19200, -1200, 48, "hold-deadline"),
                         tuple(x[k] for k in ("slots_per_node", "concurrent_slots",
                         "waves", "planned_finish_seconds", "slack_seconds",
                         "max_attempts_in_window", "decision")))

    def test_license_expansion(self):
        x = self.run_model(license_units_available=36)
        self.assertEqual((16, 4, 15480, 2520, "fits-model"), tuple(x[k] for k in
                         ("concurrent_slots", "waves", "planned_finish_seconds",
                          "slack_seconds", "decision")))

    def test_no_tokens(self):
        self.assertEqual("hold-no-slot", self.run_model(license_units_available=0)["decision"])

    def test_no_license_required(self):
        self.assertNotIn("license_units", self.run_model(license_units_per_attempt=0)["pool_limits"])

    def test_resource_fragmentation(self):
        self.assertEqual("hold-no-slot", self.run_model(memory_gib_per_attempt=257)["decision"])

    def test_gpu_bound(self):
        x = self.run_model(gpus_per_node=2, gpus_per_attempt=2, license_units_per_attempt=0)
        self.assertEqual((1, 10), (x["slots_per_node"], x["concurrent_slots"]))

    def test_gpu_unavailable(self):
        self.assertEqual("hold-no-slot", self.run_model(gpus_per_attempt=1)["decision"])

    def test_final_partial_wave(self):
        self.assertEqual(2, self.run_model(members=13, extra_attempts=0)["waves"])

    def test_exact_deadline(self):
        self.assertEqual("fits-model", self.run_model(deadline_seconds=19200)["decision"])
        self.assertEqual("hold-deadline", self.run_model(deadline_seconds=19199)["decision"])

    def test_overhead_consumes_window(self):
        self.assertEqual(0, self.run_model(deadline_seconds=200)["max_attempts_in_window"])

    def test_invalid_fields(self):
        for v in (True, -1, 0, 1.2, float("nan"), 10**13):
            with self.subTest(v=v):
                with self.assertRaises(ValueError):
                    self.run_model(cores_per_attempt=v)
        with self.assertRaises(ValueError):
            self.run_model(typo=1)

    def test_cli_hold_and_invalid(self):
        r = subprocess.run([sys.executable, str(script), str(base/"ensemble-deadline-fixture.json")],
                           capture_output=True, text=True)
        self.assertEqual(1, r.returncode)
        self.assertEqual("hold-deadline", json.loads(r.stdout)["decision"])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"duplicate.json"
            p.write_text('{"members": 1, "members": 2}')
            bad = subprocess.run([sys.executable, str(script), str(p)], capture_output=True)
            self.assertEqual(2, bad.returncode)
            self.assertIn(b"duplicate", bad.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
