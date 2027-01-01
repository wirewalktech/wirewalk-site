import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("gate", ROOT / "assets/lab-tools/strong-scaling-gate.py")
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)
FIXTURE = ROOT / "assets/lab-tools/strong-scaling-gate-fixture.csv"
SOURCE = FIXTURE.read_text()

class ScalingGateTest(unittest.TestCase):
    def assess(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            path.write_text(content)
            return GATE.assess(path, "base", 1.6, 1.3)
    def test_fixture(self):
        r = self.assess(SOURCE)["candidates"]
        self.assertEqual(r["layout-a"]["decision"], "pass")
        self.assertEqual(r["layout-b"]["decision"], "hold")
        self.assertEqual(r["layout-c"], {"decision":"hold","unaccepted_blocks":["b2","b3"]})
    def test_unit_hours_ratio(self):
        r = self.assess(SOURCE)["candidates"]["layout-a"]
        self.assertAlmostEqual(r["maximum_paired_allocation_hours_ratio"], 1.125)
        self.assertAlmostEqual(r["median_paired_speedup"], 1.785714, places=6)
    def test_missing_block(self):
        with self.assertRaises(ValueError):
            self.assess(SOURCE.replace("b3,layout-a,fixed-synthetic-v1,8,54,accepted\n", ""))
    def test_mixed_work(self):
        with self.assertRaises(ValueError):
            self.assess(SOURCE.replace("b1,layout-a,fixed-synthetic-v1", "b1,layout-a,other"))
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.assess(SOURCE + "b1,layout-a,fixed-synthetic-v1,8,56,accepted\n")
    def test_nan(self):
        with self.assertRaises(ValueError):
            self.assess(SOURCE.replace(",56,accepted", ",NaN,accepted"))
    def test_failed_baseline(self):
        with self.assertRaises(ValueError):
            self.assess(SOURCE.replace(",100,accepted", ",100,failed"))
    def test_unrun_seconds(self):
        with self.assertRaises(ValueError):
            self.assess(SOURCE.replace(",8,,not_run", ",8,10,not_run"))
    def test_units_change(self):
        with self.assertRaises(ValueError):
            self.assess(SOURCE.replace(",8,56,accepted", ",12,56,accepted"))
if __name__ == "__main__":
    unittest.main()
