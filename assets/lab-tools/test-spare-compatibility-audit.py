#!/usr/bin/env python3
import importlib.util
import itertools
import json
from pathlib import Path
import random
import unittest

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("audit",ROOT/"spare-compatibility-audit.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)

def exhaustive(left, graph):
    return max(sum(x is not None for x in choices)
               for choices in itertools.product(*(tuple(graph[d])+(None,) for d in left))
               if len([x for x in choices if x is not None])==len(set(x for x in choices if x is not None)))

class TestAudit(unittest.TestCase):
    def fixture(self):
        return json.loads((ROOT/"spare-compatibility-fixture.json").read_text())
    def test_known(self):
        result=mod.audit(self.fixture())
        self.assertEqual(result["decision"],"fail")
        a,b,c,d=result["scenarios"].values()
        self.assertEqual(a["confirmed_assignment"],{"D-flex":"S-local","D-local":"S-flex"})
        self.assertEqual(b["decision"],"indeterminate")
        self.assertEqual(len(b["unresolved_witness_edges"]),1)
        self.assertEqual(c["deficit_witness"]["shortfall"],1)
        self.assertEqual(d["possible_count"],1)
    def test_pair_deficiency(self):
        left=["a","b"];g={"a":["s"],"b":["s"]}
        m=mod.matching(left,g)
        self.assertEqual(mod.deficit(left,g,m),{"demands":["a","b"],"possible_spares":["s"],"shortfall":1})
    def test_invalid(self):
        for alter in (
          lambda x:x["expected_spares"].append(x["expected_spares"][0]),
          lambda x:x["availability"].append(x["availability"][0]),
          lambda x:x["eligibility"].append({"demand":"outsider","spare":"S-flex","state":"yes"}),
          lambda x:x["scenarios"].pop(2) and x["scenarios"].pop(2),
          lambda x:x["availability"][0].update(state=True)):
            x=self.fixture();alter(x)
            with self.assertRaises(ValueError):mod.audit(x)
        with self.assertRaises(ValueError):mod.reject_duplicate_keys([("a",1),("a",2)])
    def test_unknown_missing(self):
        x={"expected_spares":["s"],"expected_demands":["d"],"availability":[],"eligibility":[],"scenarios":[{"id":"c","demands":["d"]}]}
        self.assertEqual(mod.audit(x)["decision"],"indeterminate")
        x["availability"]=[{"spare":"s","state":"no"}]
        self.assertEqual(mod.audit(x)["decision"],"fail")
    def test_random_bounds(self):
        rng=random.Random(728)
        for _ in range(600):
            left=[f"d{i}" for i in range(rng.randint(1,4))]
            right=[f"s{i}" for i in range(rng.randint(1,4))]
            states={(d,s):rng.choice(("yes","no","unknown")) for d in left for s in right}
            av={s:rng.choice(("yes","no","unknown")) for s in right}
            x=dict(expected_spares=right,expected_demands=left,
              availability=[dict(spare=s,state=v) for s,v in av.items()],
              eligibility=[dict(demand=d,spare=s,state=v) for (d,s),v in states.items()],
              scenarios=[dict(id="case",demands=left)])
            low={d:[s for s in right if av[s]=="yes" and states[d,s]=="yes"] for d in left}
            high={d:[s for s in right if av[s]!="no" and states[d,s]!="no"] for d in left}
            out=mod.audit(x)["scenarios"]["case"]
            self.assertEqual(out["confirmed_count"],exhaustive(left,low))
            self.assertEqual(out["possible_count"],exhaustive(left,high))
            for g,k in [(low,"confirmed_assignment"),(high,"possible_assignment")]:
                m=out[k];self.assertEqual(len(m),len(set(m.values())))
                self.assertTrue(all(s in g[d] for d,s in m.items()))
            if out["decision"]=="fail":
                w=out["deficit_witness"]
                neighbors={s for d in w["demands"] for s in high[d]}
                self.assertEqual(neighbors,set(w["possible_spares"]))
                self.assertEqual(len(w["demands"])-len(neighbors),w["shortfall"])
                self.assertGreater(w["shortfall"],0)

if __name__=="__main__":unittest.main(verbosity=2)
