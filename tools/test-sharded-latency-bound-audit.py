#!/usr/bin/env python3
"""Offline known answers, malformed manifest tests, full enumeration of small intervals."""
import copy
import importlib.util
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "assets/lab-tools/sharded-latency-bound-audit.py"
FIXTURE = ROOT / "assets/lab-tools/sharded-latency-bound-fixture.json"
SPEC = importlib.util.spec_from_file_location("latency_audit", TOOL)
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


def manifest():
    return json.loads(FIXTURE.read_text())


class Tests(unittest.TestCase):
    def test_known_answer(self):
        r = M.audit(manifest())
        self.assertEqual((r["offered"],r["observed_success"],r["missing"],r["failed"]), (10,8,1,1))
        self.assertEqual((r["deadline"]["definite_success_count"],r["deadline"]["possible_success_count"]), (5,8))
        self.assertEqual((r["quantile"]["rank"],r["quantile"]["lower_ns"],r["quantile"]["upper_ns"]), (8,201,None))
        self.assertEqual(r["decision"],"hold")

    def test_gate_edges_and_zero(self):
        a=manifest()
        a["required_success"]={"numerator":1,"denominator":2}
        a["quantile"]={"numerator":1,"denominator":2}
        a["quantile_limit_ns"]=190
        r=M.audit(a)
        self.assertEqual(r["decision"],"eligible_for_review")
        a["required_success"]={"numerator":9,"denominator":10}
        a["quantile_limit_ns"]=0
        r=M.audit(a)
        self.assertEqual((r["deadline"]["decision"],r["quantile"]["decision"]),("fail","fail"))
        for s in a["shards"]:
            s.update(offered=0,failed=0,missing=0,bins=[])
        r=M.audit(a)
        self.assertEqual(r["decision"],"hold")
        self.assertIsNone(r["quantile"]["rank"])

    def test_malformed(self):
        mutations = [
            lambda m:m["shards"][0].update(offered=7),
            lambda m:m["shards"][0]["bins"][1].update(low_ns=100),
            lambda m:m["shards"][0]["bins"][0].update(count=True),
            lambda m:m["shards"][0].update(id="B"),
            lambda m:m["shards"][1]["bins"].append({"low_ns":1000,"high_ns":1001,"count":1}),
            lambda m:m["expected_shards"].append("C"),
            lambda m:m.update(unit="us"),
            lambda m:m.update(quantile={"numerator":2,"denominator":1}),
            lambda m:m["shards"][0]["bins"][0].update(high_ns=-1),
            lambda m:m.update(extra="no")
        ]
        for mutate in mutations:
            a=manifest()
            mutate(a)
            with self.assertRaises(ValueError):
                M.audit(a)

    def test_cli(self):
        proc=subprocess.run([sys.executable,str(TOOL),str(FIXTURE)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,1)
        self.assertEqual(json.loads(proc.stdout),M.audit(manifest()))
        self.assertEqual(proc.stderr,"")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.json"
            for data in ('{"unit":"ns","unit":"ns"}', ' '* (M.MAX_BYTES+1)):
                p.write_text(data)
                proc=subprocess.run([sys.executable,str(TOOL),str(p)],capture_output=True,text=True)
                self.assertEqual(proc.returncode,2)
                self.assertFalse(proc.stdout)

    def test_enumerated_oracles(self):
        rng=random.Random(1027)
        for _ in range(600):
            n=rng.randrange(1,5)
            intervals=[(rng.randrange(6),rng.randrange(3)) for _ in range(n)]
            intervals=[(lo,lo+w) for lo,w in intervals]
            qn=rng.randrange(1,5)
            deadline=rng.randrange(8)
            missing=rng.randrange(2)
            roster=[str(i) for i in range(n)]
            a={"revision":"fixture","cohort":"tiny","unit":"ns","expected_shards":roster,
               "deadline_ns":deadline,"required_success":{"numerator":1,"denominator":2},
               "quantile":{"numerator":qn,"denominator":4},"quantile_limit_ns":deadline,
               "shards":[{"id":str(i),"offered":1+(missing if i==0 else 0),"failed":0,
                          "missing":missing if i==0 else 0,
                          "bins":[{"low_ns":lo,"high_ns":hi,"count":1}]} for i,(lo,hi) in enumerate(intervals)]}
            rank=(n*qn+3)//4
            worlds=list(itertools.product(*(range(lo,hi+1) for lo,hi in intervals)))
            observed=[sorted(w)[rank-1] for w in worlds]
            eligible=[sum(x<=deadline for x in w) for w in worlds]
            r=M.audit(a)
            self.assertEqual((r["quantile"]["lower_ns"],r["quantile"]["upper_ns"]),(min(observed),max(observed)))
            self.assertEqual((r["deadline"]["definite_success_count"],r["deadline"]["possible_success_count"]),(min(eligible),max(eligible)+missing))

if __name__ == "__main__":
    unittest.main(verbosity=2)
