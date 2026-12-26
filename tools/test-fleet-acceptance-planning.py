#!/usr/bin/env python3
import importlib.util, itertools, unittest
from fractions import Fraction
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'assets/lab-tools/fleet-acceptance-planning.py'
spec=importlib.util.spec_from_file_location('plan',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class TestPlanning(unittest.TestCase):
    def test_exact_enumeration(self):
        for n in range(1,8):
            for d in range(1,n+1):
                for k in range(n+1):
                    combos=list(itertools.combinations(range(n),k))
                    self.assertEqual(m.detection(n,d,k),Fraction(sum(any(x<d for x in c) for c in combos),len(combos)))
    def test_minimum(self):
        s=m.minimum_sample(128,6,Fraction(95,100))
        self.assertGreaterEqual(m.detection(128,6,s),Fraction(95,100))
        self.assertLess(m.detection(128,6,s-1),Fraction(95,100))
    def test_single_defect(self):
        self.assertEqual(m.minimum_sample(100,1,Fraction(95,100)),95)
    def test_invalid_sampling(self):
        for a in [(0,1,0),(8,0,1),(8,9,1),(8,3,10)]:
            with self.assertRaises(ValueError):m.detection(*a)
    def test_capacity_loss(self):
        self.assertEqual(m.capacity({'A':16,'B':16,'C':8},12),[('none',40,2,16),('A',24,1,16),('B',24,1,16),('C',32,2,16)])
    def test_capacity_width(self):
        with self.assertRaises(ValueError):m.capacity({'A':16},0)
    def test_pairs(self):
        self.assertEqual(m.compare([{'block':'1','status':'accepted','order':'AB','a_seconds':'20','b_seconds':'10'}]),(1,2.,2.,2.))
    def test_invalid_pairs(self):
        row={'block':'1','status':'accepted','order':'AB','a_seconds':'20','b_seconds':'10'}
        for invalid in [[row,row],[dict(row,status='failed')],[dict(row,a_seconds='nan')],[dict(row,b_seconds='0')],[]]:
            with self.assertRaises(ValueError):m.compare(invalid)
    def test_cost_model(self):
        self.assertEqual(m.costs(800,200,1000,500,250),(1000,1,2,4))
    def test_invalid_cost(self):
        for args in [(0,0,10,9,0),(1,2,5,6,1),(1,2,10,5,6),(1,2,10,5,float('nan'))]:
            with self.assertRaises(ValueError):m.costs(*args)
if __name__=='__main__':unittest.main()
