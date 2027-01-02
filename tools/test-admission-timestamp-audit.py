#!/usr/bin/env python3
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
root = Path(__file__).resolve().parents[1]
script = root/'assets/lab-tools/admission-timestamp-audit.py'
fixture = root/'assets/lab-tools/admission-timestamp-fixture.json'
spec = importlib.util.spec_from_file_location('audit', script)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
data = json.loads(fixture.read_text())


class AuditTest(unittest.TestCase):
    def test_fixture(self):
        full, partial = mod.audit(data)['cohorts']
        self.assertEqual(full['outcomes'], dict(accepted=4, rejected=0, pending=0, missing=0))
        self.assertEqual(partial['outcomes'], dict(accepted=1, rejected=1, pending=1, missing=1))
        self.assertEqual(full['intervals']['accepted_release_to_decision'],
                         dict(n=4, p50_seconds=45, p95_seconds=65, max_seconds=65))
        self.assertEqual(partial['intervals']['pending_age']['max_seconds'], 90)
        self.assertEqual(partial['intervals']['eligible_to_start']['n'], 1)
        self.assertEqual(partial['intervals']['accepted_release_to_decision']['p95_seconds'], 12)

    def test_invalid_fields(self):
        for field, value in [('submit',99),('eligible',None),('start',True),
                             ('end',201),('decision',120),('id','e'),
                             ('outcome','pending'),('id','b')]:
            with self.subTest(field=field, value=value):
                d = copy.deepcopy(data)
                d['cohorts'][0]['records'][0][field] = value
                with self.assertRaises(ValueError): mod.audit(d)

    def test_accepted_missing_end(self):
        d = copy.deepcopy(data)
        d['cohorts'][0]['records'][0]['end'] = None
        with self.assertRaises(ValueError):mod.audit(d)

    def test_mismatched_release(self):
        d=copy.deepcopy(data);d['cohorts'][1]['records'][0]['release']=99
        with self.assertRaises(ValueError):mod.audit(d)

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            json.loads('{"id":"a","id":"b"}', object_pairs_hook=mod.unique_object)

    def test_zero_observations(self):
        d=copy.deepcopy(data); d['cohorts'][0]['records']=[]
        c=mod.audit(d)['cohorts'][0]
        self.assertEqual(c['outcomes']['missing'],4)
        self.assertIsNone(c['intervals']['before_submission']['p50_seconds'])

    def test_nearest_rank(self):
        for n in range(1,101):
            r=mod.distribution(list(range(1,n+1)))
            self.assertEqual(r['p95_seconds'], (95*n+99)//100)
            self.assertEqual(r['p50_seconds'], (50*n+99)//100)

    def test_cli_hold(self):
        p=subprocess.run([sys.executable,str(script),str(fixture)],capture_output=True,text=True)
        self.assertEqual(p.returncode,1)
        self.assertEqual(json.loads(p.stdout),mod.audit(data))

if __name__ == '__main__':
    unittest.main()
