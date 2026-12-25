"""Offline behavioral tests. Run from the directory containing the bundled files."""
import copy
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent
SCRIPT = ROOT / 'dns-view-compare.py'
LEFT = json.loads((ROOT / 'dns-view-left.json').read_text())
RIGHT = json.loads((ROOT / 'dns-view-right.json').read_text())


class ComparisonTests(unittest.TestCase):
    def run_case(self, left, right, code, phrase=None):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = pathlib.Path(tmp) / 'a.json', pathlib.Path(tmp) / 'b.json'
            a.write_text(json.dumps(left))
            b.write_text(json.dumps(right))
            p = subprocess.run([sys.executable, str(SCRIPT), str(a), str(b)],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, code, p.stdout + p.stderr)
            if phrase:
                self.assertIn(phrase, p.stdout + p.stderr)

    def test_record_order_and_ttl(self):
        self.run_case(LEFT, RIGHT, 0, 'Same alias path')

    def test_changed_endpoint(self):
        r = copy.deepcopy(RIGHT)
        r['Answer'][0]['data'] = '192.0.2.12'
        self.run_case(LEFT, r, 1, 'Views differ')

    def test_one_nxdomain(self):
        r = copy.deepcopy(RIGHT)
        r['Status'], r['Answer'] = 3, []
        self.run_case(LEFT, r, 1, 'Status=3')

    def test_nxdomain_and_servfail(self):
        a, b = copy.deepcopy(LEFT), copy.deepcopy(RIGHT)
        a['Status'], a['Answer'] = 3, []
        b['Status'], b['Answer'] = 2, []
        self.run_case(a, b, 3, 'Neither view')

    def test_question_mismatch(self):
        r = copy.deepcopy(RIGHT)
        r['Question'][0]['name'] = 'other.example.test.'
        self.run_case(LEFT, r, 2, 'questions differ')

    def test_truncated(self):
        r = copy.deepcopy(RIGHT)
        r['TC'] = True
        self.run_case(LEFT, r, 2, 'truncated')

    def test_invalid_status(self):
        r = copy.deepcopy(RIGHT)
        r['Status'] = False
        self.run_case(LEFT, r, 2, 'invalid DNS Status')

    def test_unrelated_records_not_counted(self):
        r = copy.deepcopy(RIGHT)
        r['Answer'][0]['name'] = 'unrelated.example.test.'
        self.run_case(LEFT, r, 1, 'Views differ')

    def test_cname_cycle(self):
        r = copy.deepcopy(RIGHT)
        r['Answer'] = [r['Answer'][1], {"name":"edge.example.test.","type":5,"TTL":60,"data":"service.example.test."}]
        self.run_case(LEFT, r, 2, 'CNAME cycle')

    def test_cname_conflict(self):
        r = copy.deepcopy(RIGHT)
        r['Answer'].append({"name":"service.example.test.","type":5,"TTL":60,"data":"other.example.test."})
        self.run_case(LEFT, r, 2, 'conflicting CNAME')

    def test_aaaa_normalization(self):
        a, b = copy.deepcopy(LEFT), copy.deepcopy(RIGHT)
        for d in (a, b):
            d['Question'][0]['type'] = 28
            d['Answer'] = [rr for rr in d['Answer'] if rr['type'] == 5]
        a['Answer'].append({"name":"edge.example.test.","type":28,"TTL":60,"data":"2001:db8::1"})
        b['Answer'].append({"name":"edge.example.test.","type":28,"TTL":42,"data":"2001:0db8:0000:0000:0000:0000:0000:0001"})
        self.run_case(a, b, 0, '2001:db8::1')

    def test_wrong_address_family(self):
        r = copy.deepcopy(RIGHT)
        r['Answer'][0]['data'] = '2001:db8::1'
        self.run_case(LEFT, r, 2, 'does not match question type')

    def test_no_terminal_address(self):
        a, b = copy.deepcopy(LEFT), copy.deepcopy(RIGHT)
        for d in (a, b):
            d['Answer'] = [rr for rr in d['Answer'] if rr['type'] == 5]
        self.run_case(a, b, 3, 'Neither view')


if __name__ == '__main__':
    unittest.main(verbosity=2)
