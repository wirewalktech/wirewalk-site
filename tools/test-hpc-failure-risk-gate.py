import importlib.util,json,random,math,unittest
from pathlib import Path
p=Path(__file__).parent/'hpc-failure-risk-gate.py'
if not p.exists():p=Path(__file__).parents[1]/'assets/lab-tools/hpc-failure-risk-gate.py'
spec=importlib.util.spec_from_file_location('gate',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def s(n=400,k=0,target=.01,iid=True):
    return dict(id='case',trials=n,failures=k,target_failure_probability=target,iid_justified=iid)
def d(*rows,frozen=True):
    return dict(family_confidence=.95,plan_frozen_before_trials=frozen,strata=list(rows))
class Tests(unittest.TestCase):
    def test_zero_boundary(self):
        self.assertEqual(m.zero_failure_plan(.05,.01),299)
        self.assertEqual(m.audit(d(s(298)))['status'],'hold')
        self.assertEqual(m.audit(d(s(299)))['status'],'eligible-for-review')
    def test_multiple_strata(self):
        a,b,c=[dict(s(408),id=x) for x in ['a','b','c']]
        self.assertEqual(m.audit(d(a,b,c))['status'],'eligible-for-review')
        a['trials']=407
        self.assertEqual(m.audit(d(a,b,c))['status'],'hold')
    def test_all_fail(self):
        self.assertEqual(m.upper(10,10,.05),1)
        self.assertEqual(m.audit(d(s(10,10)))['status'],'hold')
    def test_assumptions(self):
        for case in (d(s(iid=False)),d(s(),frozen=False)):
            x=m.audit(case)
            self.assertEqual(x['status'],'hold')
            self.assertIsNone(x['strata'][0]['conditional_upper_failure_probability'])
    def test_high_failure_hold(self):
        self.assertEqual(m.audit(d(s(400,1)))['status'],'hold')
        self.assertEqual(m.audit(d(s(1000,1)))['status'],'eligible-for-review')
    def test_invalid(self):
        for v in (d(s(0)),d(s(1,2)),d(s(target=float('nan'))),d(s(),s()),d(s(n=True))):
            with self.assertRaises(m.Invalid):m.audit(v)
        with self.assertRaises(m.Invalid):m.unique_pairs([('x',1),('x',2)])
        with self.assertRaises(m.Invalid):m.reject_constant('NaN')
    def test_small_exact_sum_oracle(self):
        rng=random.Random(973)
        for _ in range(300):
            n=rng.randrange(1,40);k=rng.randrange(n+1);p=rng.uniform(.001,.999)
            exact=sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k+1))
            self.assertAlmostEqual(math.exp(m.logcdf(k,n,p)),exact,places=12)
    def test_conditional_bound(self):
        for n,k in [(100,0),(500,1),(200,42),(100,99),(10000,50)]:
            p=m.upper(k,n,.05)
            self.assertLess(abs(m.logcdf(k,n,p)-math.log(.05)),3e-8)
if __name__=='__main__':unittest.main()
