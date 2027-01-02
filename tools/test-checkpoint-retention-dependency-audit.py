#!/usr/bin/env python3
import copy
import importlib.util
import json
from pathlib import Path
import random
import unittest

R = Path(__file__).resolve().parents[1]/"assets/lab-tools"
spec=importlib.util.spec_from_file_location("audit", R/"checkpoint-retention-dependency-audit.py")
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
fixture=json.loads((R/"checkpoint-retention-fixture.json").read_text())

class Cases(unittest.TestCase):
    def test_shared_dependencies(self):
        res=audit.analyze(fixture)
        self.assertEqual(res["status"], "eligible-for-review")
        self.assertEqual(res["protected_declared_bytes"],1380)
        self.assertEqual(res["retire_outside_not_declared_absent_bytes"],430)
    def test_shared_base_hold(self):
        d=copy.deepcopy(fixture)
        d["proposed_retire"].append("base")
        res=audit.analyze(d)
        self.assertEqual(res["status"],"hold")
        self.assertEqual(res["retire_conflicts"],["base"])
        self.assertTrue(all(not x["declared_ready"] for x in res["roots"].values()))
    def test_absent_and_unverified(self):
        d=copy.deepcopy(fixture)
        d["objects"][0]["state"]="absent"
        d["objects"][1]["state"]="unverified"
        res=audit.analyze(d)
        self.assertEqual(res["status"],"hold")
        self.assertEqual(res["roots"]["point-A"]["absent"],["base"])
        self.assertEqual(res["roots"]["point-A"]["unverified"],["delta-A"])
        self.assertEqual(res["roots"]["point-B"]["unverified"],[])
    def test_outside_unverified_and_absent(self):
        d=copy.deepcopy(fixture)
        d["objects"][6]["state"]="unverified"
        d["objects"][7]["state"]="absent"
        res=audit.analyze(d)
        self.assertEqual(res["status"],"eligible-for-review")
        self.assertEqual(res["retire_outside_not_declared_absent_bytes"],400)
    def test_cycles_and_unknown(self):
        for deps in (["point-A"],["missing"]):
            with self.subTest(deps=deps):
                d=copy.deepcopy(fixture)
                d["objects"][0]["requires"]=deps
                with self.assertRaises(ValueError): audit.analyze(d)
    def test_bad_input(self):
        for key,val in (("bytes",True),("state",[]),("id","../bad"),("requires",["base","base"])):
            d=copy.deepcopy(fixture);d["objects"][1][key]=val
            with self.assertRaises(ValueError): audit.analyze(d)
        with self.assertRaises(ValueError): json.loads('{"x":1,"x":2}',object_pairs_hook=audit.unique_keys)
    def test_invalid_targets(self):
        for root in ([],["missing"],["base","base"]):
            d=copy.deepcopy(fixture); d["keep"]=root
            with self.assertRaises(ValueError): audit.analyze(d)
    def test_random_transitive_oracle(self):
        rng=random.Random(20270101)
        for _ in range(400):
            n=rng.randint(1,15); names=[str(i) for i in range(n)]
            objects=[{"id":str(i),"bytes":rng.randint(0,100),"state":rng.choice(sorted(audit.STATES)),
                      "requires":[str(j) for j in range(i) if rng.random()<0.25]} for i in range(n)]
            roots=rng.sample(names,rng.randint(1,n)); retire=rng.sample(names,rng.randint(0,n))
            d={"objects":objects,"keep":roots,"proposed_retire":retire}
            res=audit.analyze(d)
            # Independent monotone Boolean reachability matrix relaxation.
            reach=[[i==j or str(j) in objects[i]["requires"] for j in range(n)] for i in range(n)]
            for k in range(n):
                for i in range(n):
                    for j in range(n):
                        reach[i][j] |= reach[i][k] and reach[k][j]
            needed={str(j) for j in range(n) if any(reach[int(r)][j] for r in roots)}
            self.assertEqual(set(res["protected_objects"]),needed)
            self.assertEqual(res["retire_conflicts"],sorted(needed & set(retire)))
            self.assertEqual(res["protected_declared_bytes"],sum(objects[int(k)]["bytes"] for k in needed))
            ready=not (needed & set(retire)) and all(objects[int(k)]["state"]=="verified" for k in needed)
            self.assertEqual(res["status"]=="eligible-for-review",ready)

if __name__=="__main__": unittest.main()
