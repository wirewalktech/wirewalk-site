#!/usr/bin/env python3
import copy
import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

root=Path(__file__).resolve().parent.parent
script=root/"assets/lab-tools/checkpoint-capacity-envelope.py"
spec=importlib.util.spec_from_file_location("audit",script)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
fixture=json.loads((script.parent/"checkpoint-capacity-fixture.json").read_text())

def event(t,op,g,w="a",**kw):
    return {"time_s":t,"op":op,"workload":w,"generation":g,**kw}

def small(events, base=0, cap=100, minimum=1):
    return {"pools":{"p":{"usable_bytes":cap,"baseline_bytes":base}},"workloads":{"a":{"minimum_committed":minimum}},"events":events}

def reserve(t,g,n=20):
    return event(t,"reserve",g,bytes_by_pool={"p":n})

class Tests(unittest.TestCase):
    def test_fixture(self):
        r=module.audit(fixture)
        self.assertEqual(r["status"],"HOLD")
        self.assertEqual([(x["kind"],x["event"]) for x in r["findings"]],[("capacity",5),("retention",12)])
        self.assertEqual(r["pools"]["parallel"]["peak_free_bytes"],-20)
        self.assertEqual(r["pools"]["burst"]["peak_bytes"],95)

    def test_equal_time_order(self):
        e=[reserve(0,"old",60),event(0,"commit","old"),reserve(1,"new",60),event(1,"commit","new"),event(1,"delete","old")]
        r=module.audit(small(e))
        self.assertEqual(r["pools"]["p"]["peak_bytes"],120)
        self.assertEqual(r["findings"][0]["event"],3)
        e=[e[0],e[1],e[4],e[2],e[3]]
        r=module.audit(small(e))
        self.assertEqual(r["pools"]["p"]["peak_bytes"],60)
        self.assertEqual(r["findings"][0]["kind"],"retention")

    def test_aborted_not_free(self):
        r=module.audit(small([reserve(0,"old",40),event(0,"commit","old"),reserve(1,"failed",40),event(2,"abort","failed"),reserve(3,"new",40),event(4,"commit","new")]))
        self.assertEqual(r["pools"]["p"]["peak_bytes"],120)
        self.assertEqual(r["unfinished_or_aborted_reservations"][0]["generation"],"failed")
        self.assertEqual(r["committed_by_workload"]["a"],2)

    def test_explicit_cleanup(self):
        r=module.audit(small([reserve(0,"old",40),event(0,"commit","old"),reserve(1,"failed",40),event(2,"abort","failed"),event(3,"delete","failed"),reserve(3,"new",40),event(4,"commit","new"),event(5,"delete","old")]))
        self.assertEqual(r["status"],"PASS_MODEL")
        self.assertEqual(r["pools"]["p"]["peak_bytes"],80)
        self.assertEqual(r["pools"]["p"]["final_bytes"],40)

    def test_baseline_and_final_retention(self):
        r=module.audit(small([reserve(0,"x"),event(1,"abort","x"),event(1,"delete","x")],base=101))
        self.assertEqual([x["kind"] for x in r["findings"]],["capacity","capacity","final-retention"])
        self.assertEqual(r["findings"][0]["event"],0)

    def test_no_duplicate_generation(self):
        l=[reserve(0,"x"),event(1,"abort","x"),event(2,"delete","x"),reserve(3,"x")]
        with self.assertRaises(ValueError):module.audit(small(l))

    def test_lifecycle_fail_closed(self):
        for e in [[event(0,"commit","x")],[reserve(0,"x"),event(0,"delete","x")],[reserve(0,"x"),event(0,"abort","x"),event(1,"commit","x")],[reserve(0,"x"),event(0,"commit","x"),event(1,"commit","x")],[reserve(1,"x"),event(0,"commit","x")]]:
            with self.assertRaises(ValueError): module.audit(small(e))

    def test_invalid_schema(self):
        for invalid in [True,0,-1,1.5,"20"]:
            with self.assertRaises(ValueError):module.audit(small([reserve(0,"x",invalid)]))
        bad=copy.deepcopy(fixture);bad["events"][0]["bytes_by_pool"]={"unknown":20}
        with self.assertRaises(ValueError):module.audit(bad)
        bad=copy.deepcopy(fixture);bad["events"][0]["accepted"]=True
        with self.assertRaises(ValueError):module.audit(bad)

    def test_unknown_workload(self):
        with self.assertRaises(ValueError):module.audit(small([event(0,"reserve","x",w="b",bytes_by_pool={"p":5})]))

    def test_cli_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"f.json"
            for raw in ['{"pools":{},"pools":{}}', '{"x":NaN}', '['*1200+']'*1200, '{}', ' '*2_000_001]:
                p.write_text(raw)
                proc=subprocess.run([sys.executable,str(script),str(p)],capture_output=True,text=True)
                self.assertEqual(proc.returncode,2,proc.stderr)
                self.assertIn("invalid input",proc.stderr)

    def test_cli_hold_and_pass(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"f.json"
            for m,rc in [(fixture,1),(small([reserve(0,"x"),event(1,"commit","x")]),0)]:
                p.write_text(json.dumps(m))
                proc=subprocess.run([sys.executable,str(script),str(p)],capture_output=True,text=True)
                self.assertEqual(proc.returncode,rc)
                self.assertIn("status",json.loads(proc.stdout))

    def test_oracle_seeded(self):
        rng=random.Random(20270101)
        for _ in range(1000):
            n=rng.randrange(1,20); limit=rng.randrange(10,200); baseline=rng.randrange(0,20)
            arr=[]; active={}; committed=set(); maximum=baseline; final=baseline; holds=[]
            for i in range(n):
                g=str(i);v=rng.randrange(1,60)
                arr.append(reserve(i,g,v));active[g]=v
                occupancy=baseline+sum(active.values())
                maximum=max(maximum,occupancy)
                abort=rng.randrange(4)==0
                arr.append(event(i,"abort" if abort else "commit",g))
                if not abort: committed.add(g)
                if rng.randrange(2)==0:
                    delete=rng.choice(list(active))
                    arr.append(event(i,"delete",delete));del active[delete];committed.discard(delete)
                final=baseline+sum(active.values())
            r=module.audit(small(arr,base=baseline,cap=limit))
            self.assertEqual((r["pools"]["p"]["peak_bytes"],r["pools"]["p"]["final_bytes"],r["committed_by_workload"]["a"]),(maximum,final,len(committed)))
            self.assertEqual(any(x["kind"]=="capacity" for x in r["findings"]),maximum>limit)
if __name__=="__main__":unittest.main(verbosity=2)
