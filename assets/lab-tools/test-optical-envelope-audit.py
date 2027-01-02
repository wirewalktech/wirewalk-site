import copy, importlib.util, itertools, json, random, subprocess, sys, tempfile, unittest
from pathlib import Path
r=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("audit",r/"optical-envelope-audit.py")
m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
fixture=json.loads((r/'optical-envelope-fixture.json').read_text())
class Test(unittest.TestCase):
    def test_known_answer(self):
        x=m.audit(fixture)
        self.assertEqual(x['decision'],'fail')
        self.assertEqual([y['decision'] for y in x['lanes']],['pass','indeterminate','fail-high','indeterminate'])
        self.assertEqual(x['lanes'][0]['predicted_rx_mdbm'],(-2800,-700))
        self.assertEqual(x['lanes'][1]['predicted_rx_mdbm'],(-4800,-1900))
        self.assertEqual(x['lanes'][2]['predicted_rx_mdbm'],(2400,3200))
        self.assertEqual(x['lanes'][3]['missing'],['patch-B'])
    def test_enumerated(self):
        random.seed(627)
        for _ in range(600):
            def pair(a,b):
                x=random.randint(a,b); return x,x+random.randint(0,4)
            tx=pair(-8,8); components=[pair(0,4),pair(0,4),pair(0,4)]
            allowed=pair(-8,8)
            vals={t-sum(loss) for t,*loss in itertools.product(range(tx[0],tx[1]+1),*(range(a,b+1) for a,b in components))}
            lo,hi=min(vals),max(vals)
            pred=(tx[0]-sum(b for a,b in components),tx[1]-sum(a for a,b in components))
            self.assertEqual((lo,hi),pred)
            passcount=sum(allowed[0]<=v<=allowed[1] for v in vals)
            expected=('pass' if passcount==len(vals) else 'fail-low' if hi<allowed[0] else 'fail-high' if lo>allowed[1] else 'indeterminate')
            self.assertEqual(m.classify(pred,allowed),expected)
    def test_roster_missing_and_guard(self):
        d=copy.deepcopy(fixture); d['lanes']=d['lanes'][:1]
        x=m.audit(d);self.assertEqual(x['decision'],'hold');self.assertEqual(x['lanes'][1]['missing'],['lane'])
        d['expected_lanes']=['A-B:1'];self.assertEqual(m.audit(d)['decision'],'pass')
        d['lanes'][0]['rx_guard_mdb']=4000
        with self.assertRaises(m.Invalid):m.audit(d)
    def test_malformed(self):
        for edit in [
          lambda d:d['lanes'][0]['tx_mdbm'].__setitem__(0,True),
          lambda d:d['lanes'][0]['components'][0].__setitem__('loss_mdb',[-1,3]),
          lambda d:d['expected_lanes'].append('A-B:1'),
          lambda d:d['lanes'][0]['components'].append(d['lanes'][0]['components'][0]),
          lambda d:d.__setitem__('metric','OMAouter'),
          lambda d:d['lanes'][0]['components'][0].__setitem__('loss_mdb',[12,1]),
          lambda d:d['lanes'][0]['components'][0].__setitem__('loss_mdb',[0,1.5]),
        ]:
            d=copy.deepcopy(fixture);edit(d)
            with self.assertRaises(m.Invalid):m.audit(d)
    def test_cli(self):
        result=subprocess.run([sys.executable,str(r/'optical-envelope-audit.py'),str(r/'optical-envelope-fixture.json')],capture_output=True,text=True)
        self.assertEqual(result.returncode,1)
        self.assertEqual(json.loads(result.stdout)['decision'],'fail')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'duplicate.json';p.write_text('{"a":1,"a":2}')
            result=subprocess.run([sys.executable,str(r/'optical-envelope-audit.py'),str(p)],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn('duplicate key',result.stderr)
if __name__=='__main__':unittest.main(verbosity=2)
