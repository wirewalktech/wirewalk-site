#!/usr/bin/env python3
"""Independent small exhaustive oracle plus bounded search contract tests."""
import copy
import importlib.util
import itertools
import json
import random
import unittest
from pathlib import Path
root=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location("placement", root/"assets/lab-tools/mixed-job-placement-gate.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
fixture=json.loads((root/"assets/lab-tools/mixed-job-placement-fixture.json").read_text())
def oracle(data):
    cap={p["id"]:p["nodes"] for p in data["pools"]}
    for choice in itertools.product(*(j["eligible_pools"] for j in data["jobs"])):
        use=dict.fromkeys(cap,0)
        for j,p in zip(data["jobs"],choice): use[p]+=j["nodes"]
        if all(use[p]<=cap[p] for p in cap): return True
    return False
def witness_ok(data, report):
    cap={p["id"]:p["nodes"] for p in data["pools"]}
    a=report["assignment"]
    assert set(a)=={j["id"] for j in data["jobs"]}
    for j in data["jobs"]:
        p=a[j["id"]]; assert p in j["eligible_pools"]; cap[p]-=j["nodes"]
    assert min(cap.values())>=0 and cap==report["remaining_by_pool"]
class Cases(unittest.TestCase):
    def test_fixture(self):
        r=mod.solve(fixture)
        self.assertEqual(r["status"],"fits")
        witness_ok(fixture,r)
    def test_total_sufficient_but_impossible(self):
        d={"pools":[{"id":"A","nodes":5},{"id":"B","nodes":5}],
           "jobs":[{"id":str(i),"nodes":3,"eligible_pools":["A","B"]} for i in range(3)]}
        r=mod.solve(d); self.assertEqual(r["status"],"infeasible")
        self.assertIsNone(r["assignment"]); self.assertGreaterEqual(r["total_eligible_nodes"],r["requested_nodes"])
    def test_state_limit_no_false_failure(self):
        self.assertEqual(mod.solve(fixture,1)["status"],"undecided")
    def test_backtrack_from_best_fit(self):
        d={"pools":[{"id":"A","nodes":6},{"id":"B","nodes":7}],
           "jobs":[{"id":str(i),"nodes":n,"eligible_pools":["A","B"]} for i,n in enumerate([4,3,3,3])]}
        r=mod.solve(d);self.assertEqual(r["status"],"fits");witness_ok(d,r)
    def test_exhaustive_reference(self):
        rng=random.Random(17)
        for case in range(500):
            ids=["A","B","C"]
            d={"pools":[{"id":p,"nodes":rng.randrange(0,7)} for p in ids],
               "jobs":[{"id":str(i),"nodes":rng.randrange(1,5),"eligible_pools":rng.sample(ids,rng.randrange(1,4))} for i in range(rng.randrange(1,7))]}
            with self.subTest(case=case):
                r=mod.solve(d)
                self.assertEqual(r["status"],"fits" if oracle(d) else "infeasible")
                if r["status"]=="fits": witness_ok(d,r)
    def test_invalid_inputs(self):
        for change in ("bool","duplicate","unknown","empty","extra"):
            d=copy.deepcopy(fixture)
            if change=="bool":d["pools"][0]["nodes"]=True
            if change=="duplicate":d["jobs"][1]["id"]=d["jobs"][0]["id"]
            if change=="unknown":d["jobs"][0]["eligible_pools"]=["Z"]
            if change=="empty":d["jobs"][0]["eligible_pools"]=[]
            if change=="extra":d["jobs"][0]["secret"]=1
            with self.subTest(change=change): self.assertRaises(ValueError,mod.solve,d)
    def test_duplicate_json(self):
        self.assertRaises(ValueError,json.loads,'{"x":1,"x":2}',object_pairs_hook=mod.no_duplicate_keys)
if __name__=="__main__":
    unittest.main()
