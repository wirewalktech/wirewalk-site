import unittest,copy,random,json,importlib.util
from pathlib import Path
root=Path(__file__).parent
p=root/'fabric-route-capacity-audit.py'
if not p.exists():p=root.parent/'assets/lab-tools/fabric-route-capacity-audit.py'
spec=importlib.util.spec_from_file_location('audit',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
fixture=json.loads(p.with_name('fabric-route-capacity-fixture.json').read_text())
class Tests(unittest.TestCase):
    def setUp(self):self.d=copy.deepcopy(fixture)
    def test_failover(self):
        r=m.audit(self.d);self.assertEqual(r['status'],'hold')
        a,b=r['scenarios'];self.assertEqual(a['status'],'fits-declared-paths')
        self.assertEqual(b['links'][2]['headroom_mbps'],-40000)
        self.assertEqual(b['links'][3]['allocated_mbps'],200000)
    def test_exact_fit(self):
        self.d['demands'][0]['required_mbps']=90000
        for s in self.d['scenarios']:s['paths'][0]['mbps']=90000
        self.assertEqual(m.audit(self.d)['status'],'eligible-for-review')
    def test_missing(self):
        self.d['scenarios'][0]['paths'].pop()
        self.assertIn('checkpoint: allocated 0 != required 70000',m.audit(self.d)['scenarios'][0]['reasons'])
    def test_overallocation(self):
        self.d['scenarios'][0]['paths'][0]['mbps']=130001
        self.assertEqual(m.audit(self.d)['status'],'hold')
    def test_failed_route(self):
        self.d['scenarios'][1]['paths'][0]['links']=['a-s1','s1-b']
        self.assertTrue(any('unavailable' in x for x in m.audit(self.d)['scenarios'][1]['reasons']))
    def test_bad_path(self):
        for path in [['a-s1','s2-b'],['a-s1'],['a-s1','a-s1'],['not-a-link']]:
            d=copy.deepcopy(self.d);d['scenarios'][0]['paths'][0]['links']=path
            with self.assertRaises(m.Invalid):m.audit(d)
    def test_inputs(self):
        for value in [True,0,-1,1.5]:
            d=copy.deepcopy(self.d);d['links'][0]['budget_mbps']=value
            with self.assertRaises(m.Invalid):m.audit(d)
        with self.assertRaises(m.Invalid):m.unique_pairs([('x',1),('x',2)])
        self.d['scenarios'][0]['paths'].append(copy.deepcopy(self.d['scenarios'][0]['paths'][0]))
        with self.assertRaises(m.Invalid):m.audit(self.d)
    def test_independent_oracle(self):
        rng=random.Random(8767)
        for _ in range(500):
            d=copy.deepcopy(self.d)
            fits=True
            for x in d['links']:x['budget_mbps']=rng.randint(1,400000)
            for x in d['demands']:x['required_mbps']=rng.randint(1,150000)
            a,b=[x['required_mbps'] for x in d['demands']]
            for s in d['scenarios']:
                s['paths'][0]['mbps']=a;s['paths'][1]['mbps']=b
            cap=[x['budget_mbps'] for x in d['links']]
            expected=a<=min(cap[:2]) and b<=min(cap[2:]) and a+b<=min(cap[2:])
            r=m.audit(d)
            self.assertEqual(r['status']=='eligible-for-review',expected)
            self.assertEqual([x['allocated_mbps'] for x in r['scenarios'][1]['links']],[0,0,a+b,a+b])
if __name__=='__main__':unittest.main(verbosity=2)
