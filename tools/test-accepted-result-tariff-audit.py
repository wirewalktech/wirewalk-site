import copy,importlib.util,json,unittest,subprocess,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]/"assets/lab-tools"
spec=importlib.util.spec_from_file_location("tariff",R/"accepted-result-tariff-audit.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
    def setUp(self):self.x=json.loads((R/"accepted-result-tariff-fixture.json").read_text())
    def test_fixture(self):
        a=m.audit(self.x);x,y,z=a["offers"]
        self.assertEqual(x["total_microcurrency"],380000)
        self.assertEqual(x["rounded_unit_quanta"],14)
        self.assertEqual(x["unrounded_unit_seconds"],560)
        self.assertEqual(x["duplicate_accepted_attempts"],1)
        self.assertEqual(x["accepted_members"],3)
        self.assertEqual(y["total_microcurrency"],266000)
        self.assertEqual(z["missing_members"],["case-b","case-c"])
        self.assertEqual(a["complete_cohort_cost_order"],["second-tariff","minute-tariff"])
        self.assertFalse(a["all_offers_complete"])
    def test_empty_attempts(self):
        self.x["offers"][0]["attempts"]=[]
        a=m.audit(self.x)["offers"][0];self.assertEqual(a["total_microcurrency"],100000)
        self.assertIsNone(a["microcurrency_per_accepted_member_exact"])
    def test_duplicates(self):
        self.x["offers"][0]["attempts"].append(copy.deepcopy(self.x["offers"][0]["attempts"][0]))
        with self.assertRaises(ValueError):m.audit(self.x)
    def test_invalid_member(self):
        self.x["offers"][0]["attempts"][0]["member"]="alien"
        with self.assertRaises(ValueError):m.audit(self.x)
    def test_duplicate_member(self):
        self.x["required_members"]+=["case-a"]
        with self.assertRaises(ValueError):m.audit(self.x)
    def test_bad_bool(self):
        self.x["offers"][0]["attempts"][0]["accepted"]=1
        with self.assertRaises(ValueError):m.audit(self.x)
    def test_bad_period(self):
        self.x["offers"][0]["quantum_seconds"]=0
        with self.assertRaises(ValueError):m.audit(self.x)
    def test_no_offers(self):
        self.x["offers"]=[]
        with self.assertRaises(ValueError):m.audit(self.x)
    def test_fixed_cost(self):
        self.x["offers"][0]["fixed_microcurrency"]=0
        self.assertEqual(m.audit(self.x)["offers"][0]["total_microcurrency"],280000)
    def test_rounding_boundaries(self):
        self.x["required_members"]=["m"]
        o=self.x["offers"][0];self.x["offers"]=[o];o["fixed_microcurrency"]=0
        for q in range(1,13):
            o["quantum_seconds"]=q
            for sec in range(1,50):
                for n in (1,2,4):
                    o["attempts"]=[dict(id="a",member="m",allocated_units=n,billable_seconds=sec,accepted=True)]
                    want=sum(1 for _ in range(0,sec,q))*n
                    self.assertEqual(m.audit(self.x)["offers"][0]["rounded_unit_quanta"],want)
    def test_order_stable(self):
        a=m.audit(self.x)["complete_cohort_cost_order"]
        self.x["offers"].reverse()
        self.assertEqual(m.audit(self.x)["complete_cohort_cost_order"],a)
    def test_deep_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"deep.json";p.write_text("["*10000+"0"+"]"*10000)
            result=subprocess.run([sys.executable,str(R/"accepted-result-tariff-audit.py"),str(p)],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn("Invalid input:",result.stderr)
            self.assertNotIn("Traceback",result.stderr)
    def test_all_complete(self):
        self.x["offers"].pop()
        self.assertTrue(m.audit(self.x)["all_offers_complete"])
if __name__=="__main__":unittest.main(verbosity=2)
