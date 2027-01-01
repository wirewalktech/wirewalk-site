#!/usr/bin/env python3
"""Exact combinatorial and CLI tests for the margin gate."""
import importlib.util
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "assets/lab-tools/paired-performance-margin-gate.py"
spec = importlib.util.spec_from_file_location("gate", TOOL)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
def rows(v):
    return [dict(block_id=f"b{i}", order="AB" if i % 2 else "BA", baseline_seconds="100",
                 candidate_seconds=str(x), baseline_valid="true", candidate_valid="true") for i,x in enumerate(v)]
def run(v, planned=None, margin="5", alpha="5"):
    return gate.evaluate(rows(v), len(v) if planned is None else planned, margin, alpha)
class Tests(unittest.TestCase):
    def test_exact_oracle(self):
        for n in range(1, 11):
            counts = [sum(b) for b in itertools.product((0,1), repeat=n)]
            for k in range(n+1):
                self.assertEqual(gate.tail(n,k), Fraction(sum(v>=k for v in counts), len(counts)))
    def test_pass(self):
        r=run([104]*9+[108]); self.assertEqual(r["decision"],"PASS_MARGIN"); self.assertEqual(r["p_below"]["fraction"],"11/1024")
    def test_regression(self):
        self.assertEqual(run([106]*9+[100])["decision"],"REGRESSION")
    def test_ties(self):
        r=run([104]*5+[105]*5); self.assertEqual(r["decision"],"HOLD"); self.assertEqual(r["blocks_at_margin"],5)
    def test_conservative_small(self):
        self.assertEqual(run([104]*5)["decision"],"HOLD")
        self.assertEqual(run([104]*6)["decision"],"PASS_MARGIN")
    def test_incomplete(self):
        r=run([104]*6,7); self.assertEqual(r["decision"],"HOLD"); self.assertNotIn("p_below",r)
    def test_failed(self):
        a=rows([104]*8);a[0]["candidate_valid"]="false";a[0]["candidate_seconds"]=""
        r=gate.evaluate(a,8,"5","5");self.assertEqual(r["failed_blocks"],["b0"]);self.assertNotIn("p_below",r)
    def test_valid_side_time_required_even_when_pair_failed(self):
        a=rows([104]);a[0]["candidate_valid"]="false";a[0]["candidate_seconds"]="";a[0]["baseline_seconds"]=""
        with self.assertRaises(ValueError):gate.evaluate(a,1,"5","5")
        a=rows([104]);a[0]["baseline_valid"]="false";a[0]["baseline_seconds"]="";a[0]["candidate_seconds"]=""
        with self.assertRaises(ValueError):gate.evaluate(a,1,"5","5")
    def test_duplicate(self):
        a=rows([104,104]);a[1]["block_id"]=a[0]["block_id"]
        with self.assertRaises(ValueError):gate.evaluate(a,2,"5","5")
    def test_invalid_inputs(self):
        for val in ("nan","inf","0","-1","1e2","1.000000000"):
            with self.subTest(val=val),self.assertRaises(ValueError):run([val])
        for args in ((1,"-5","5"),(1,"5","0"),(1,"5","11"),(513,"5","5")):
            with self.assertRaises(ValueError):gate.evaluate(rows([104]),*args)
    def test_exact_decimal_boundary(self):
        d=rows(["0.315"]);d[0]["baseline_seconds"]="0.3"
        self.assertEqual(gate.evaluate(d,1,"5","5")["blocks_at_margin"],1)
    def test_cli(self):
        base=[sys.executable,str(TOOL)]
        p=subprocess.run(base+[str(ROOT/"assets/lab-tools/paired-performance-margin-fixture.csv"),"--planned-blocks","10","--max-slowdown-pct","5","--alpha-pct","5"],capture_output=True,text=True)
        self.assertEqual(p.returncode,0); self.assertEqual(json.loads(p.stdout)["decision"],"PASS_MARGIN")
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"bad.csv";f.write_text("not,a,valid,header\n")
            p=subprocess.run(base+[str(f),"--planned-blocks","1","--max-slowdown-pct","5","--alpha-pct","5"],capture_output=True,text=True)
            self.assertEqual(p.returncode,2);self.assertIn("input error",p.stderr)
    def test_more_than_planned(self):
        with self.assertRaises(ValueError):run([104,104],1)
if __name__=="__main__":unittest.main(verbosity=2)
