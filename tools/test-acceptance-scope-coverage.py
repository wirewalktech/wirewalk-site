#!/usr/bin/env python3
import copy
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
script = ROOT / 'assets/lab-tools/acceptance-scope-coverage.py'
spec = importlib.util.spec_from_file_location('coverage', script)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((script.parent/'acceptance-scope-fixture.json').read_text())

    def test_hold(self):
        out = mod.audit(self.data)
        self.assertEqual(out['decision'], 'HOLD')
        self.assertEqual(out['accepted_runs'], 2)
        self.assertEqual(out['cells']['solver-a-degraded']['blockers'], {'r03':'pass/pending','r04':'missing'})

    def test_pass(self):
        self.data['observations'][-1]['review'] = 'approved'
        row = copy.deepcopy(self.data['observations'][-1])
        row.update(run_id='r04', evidence='synthetic-r04')
        self.data['observations'].append(row)
        self.assertEqual(mod.audit(self.data)['decision'], 'PASS')

    def test_failed(self):
        self.data['observations'][0]['status'] = 'fail'
        self.assertEqual(mod.audit(self.data)['cells']['solver-a-normal']['blockers'], {'r01':'fail/approved'})

    def test_invalid_withheld_rejected(self):
        for status, review in [('invalid','approved'),('withheld','approved'),('pass','rejected')]:
            self.data['observations'][0].update(status=status,review=review)
            self.assertEqual(mod.audit(self.data)['cells']['solver-a-normal']['blockers']['r01'], f'{status}/{review}')

    def test_wrong_scope(self):
        for k in mod.SCOPE:
            data = copy.deepcopy(self.data)
            data['observations'][0][k] += '-different'
            with self.assertRaises(mod.Invalid):
                mod.audit(data)

    def test_unplanned(self):
        self.data['observations'][0]['run_id'] = 'new-run'
        with self.assertRaises(mod.Invalid):
            mod.audit(self.data)

    def test_duplicate_observation(self):
        self.data['observations'].append(self.data['observations'][0])
        with self.assertRaises(mod.Invalid):
            mod.audit(self.data)

    def test_duplicate_roster(self):
        self.data['cells'][1]['required_runs'].append('r01')
        with self.assertRaises(mod.Invalid):
            mod.audit(self.data)

    def test_duplicate_scope(self):
        row = copy.deepcopy(self.data['cells'][0])
        row.update(cell_id='copy', required_runs=['r99'])
        self.data['cells'].append(row)
        with self.assertRaises(mod.Invalid):
            mod.audit(self.data)

    def test_empty(self):
        self.data['cells'][0]['required_runs'] = []
        with self.assertRaises(mod.Invalid):
            mod.audit(self.data)

    def test_duplicate_key(self):
        with self.assertRaises(mod.Invalid):
            json.loads('{"schema": "a", "schema": "b"}', object_pairs_hook=mod.unique_keys)

    def test_blank_evidence(self):
        self.data['observations'][0]['evidence'] = ' '
        with self.assertRaises(mod.Invalid):
            mod.audit(self.data)


if __name__ == '__main__':
    unittest.main()
