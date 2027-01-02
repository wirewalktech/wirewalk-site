import copy
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

root = Path(__file__).resolve().parent.parent
tool = root / "assets/lab-tools/partition-ownership-audit.py"
spec = importlib.util.spec_from_file_location("audit", tool)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
fixture = json.loads(tool.with_name("partition-ownership-fixture.json").read_text())


class Tests(unittest.TestCase):
    def test_fixture(self):
        a = m.audit(fixture)
        self.assertEqual((a["unowned_elements"], a["multiply_owned_elements"], a["shards_missing_required_read"]), (1, 1, 1))
        self.assertEqual(a["invalid_ownership_spans"], [{"start":3,"end":4,"writers":2},{"start":8,"end":9,"writers":0}])
        self.assertEqual(a["status"], "hold")

    def test_corrected(self):
        d=copy.deepcopy(fixture)
        d["shards"][1]["write"]=[4,8]
        d["shards"][2]["write"]=[8,12]
        d["shards"][2]["read"]=[6,12]
        self.assertEqual(m.audit(d)["status"], "eligible-for-review")

    def test_large_coordinates(self):
        n=2**63-1
        d={"revision":"huge", "length":n,"left_radius":1,"right_radius":1,
           "shards":[{"id":"a","write":[0,n-2],"read":[0,n-1]},
                     {"id":"b","write":[n-2,n],"read":[n-3,n]}]}
        self.assertEqual(m.audit(d)["status"], "eligible-for-review")

    def test_invalid(self):
        for k,v in (("length",True),("left_radius",-1),("shards",[]),("revision","a/b")):
            d=copy.deepcopy(fixture); d[k]=v
            with self.assertRaises(m.Invalid): m.audit(d)
        for wrong in ([4,4],[-1,4],[3,13],[False,4],[0,3.0]):
            d=copy.deepcopy(fixture); d["shards"][0]["read"]=wrong
            with self.assertRaises(m.Invalid): m.audit(d)
        d=copy.deepcopy(fixture);d["shards"].append(d["shards"][0])
        with self.assertRaises(m.Invalid):m.audit(d)

    def test_cli(self):
        p=subprocess.run([sys.executable,str(tool),str(tool.with_name("partition-ownership-fixture.json"))],capture_output=True)
        self.assertEqual(p.returncode,1)
        self.assertEqual(json.loads(p.stdout),m.audit(fixture))
        with tempfile.TemporaryDirectory() as t:
            q=Path(t)/"x.json"
            for raw in ('{"revision":"a","revision":"b"}','{"junk":true}','x'*262145):
                q.write_text(raw)
                p=subprocess.run([sys.executable,str(tool),str(q)],capture_output=True)
                self.assertEqual(p.returncode,2)

    def test_independent_pointwise_oracle(self):
        rng=random.Random(29072)
        for i in range(1000):
            n=rng.randint(1,48);left=rng.randrange(n+1);right=rng.randrange(n+1)
            d={"revision":"oracle","length":n,"left_radius":left,"right_radius":right,"shards":[]}
            coverage=[0]*n; missing=0; reads=0
            for j in range(rng.randint(1,10)):
                a,b=sorted(rng.sample(range(n+1),2));x,y=sorted(rng.sample(range(n+1),2))
                d["shards"].append({"id":str(j),"write":[a,b],"read":[x,y]})
                required={t for k in range(a,b) for t in range(k-left,k+right+1) if 0<=t<n}
                missing+=not required.issubset(range(x,y));reads+=y-x
                for k in range(a,b):coverage[k]+=1
            r=m.audit(d)
            self.assertEqual(r["unowned_elements"],coverage.count(0),i)
            self.assertEqual(r["multiply_owned_elements"],sum(c>1 for c in coverage),i)
            self.assertEqual(r["shards_missing_required_read"],missing,i)
            self.assertEqual(r["declared_read_elements_including_duplicates"],reads,i)
            expanded={k:s["writers"] for s in r["invalid_ownership_spans"] for k in range(s["start"],s["end"])}
            self.assertEqual(expanded,{k:c for k,c in enumerate(coverage) if c!=1},i)
            self.assertEqual(r["status"],"hold" if missing or any(c!=1 for c in coverage) else "eligible-for-review")


if __name__ == "__main__":
    unittest.main()
