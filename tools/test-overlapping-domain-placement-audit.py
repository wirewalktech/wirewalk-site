import copy
import importlib.util
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

base = Path(__file__).resolve().parents[1] / 'assets/lab-tools'
script = base / 'overlapping-domain-placement-audit.py'
spec = importlib.util.spec_from_file_location('audit', script)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
fixture = json.loads((base / 'overlapping-domain-fixture.json').read_text())


class Tests(unittest.TestCase):
    def test_known(self):
        rows = m.audit(fixture)['scenarios']
        self.assertEqual([6, 4, 2, 2], [r['complete_groups'] for r in rows])
        self.assertEqual([0, 0, 2, 0], [r['stranded_nodes'] for r in rows])
        self.assertEqual([12, 8, 6, 4], [r['eligible_nodes'] for r in rows])
        self.assertEqual('hold-model', m.audit(fixture)['decision'])

    def test_exact_gate(self):
        x = {**fixture, 'required_groups': 2}
        self.assertEqual('fits-model', m.audit(x)['decision'])

    def test_prequalified_exclusion(self):
        x = copy.deepcopy(fixture)
        x['nodes'][0]['eligible'] = False
        r = m.audit(x)
        self.assertEqual(11, r['prequalified_nodes'])
        self.assertEqual(5, r['scenarios'][0]['complete_groups'])
        self.assertEqual(5, r['scenarios'][2]['unavailable_prequalified_nodes'])

    def test_zero_survivors(self):
        x = copy.deepcopy(fixture)
        x['scenarios'].append({'id': 'all', 'failed_dependencies': ['leaf:a', 'leaf:b', 'leaf:c']})
        row = m.audit(x)['scenarios'][-1]
        self.assertEqual(0, row['complete_groups'])
        self.assertEqual(0, row['largest_pool_nodes'])
        self.assertEqual(0, row['stranded_nodes'])

    def test_unknown_failure(self):
        x = copy.deepcopy(fixture)
        x['scenarios'][0]['failed_dependencies'] = ['typo']
        with self.assertRaises(ValueError): m.audit(x)

    def test_duplicate_node(self):
        x = copy.deepcopy(fixture)
        x['nodes'].append(copy.deepcopy(x['nodes'][0]))
        with self.assertRaises(ValueError): m.audit(x)

    def test_duplicate_scenario(self):
        x = copy.deepcopy(fixture)
        x['scenarios'].append(copy.deepcopy(x['scenarios'][0]))
        with self.assertRaises(ValueError): m.audit(x)

    def test_missing_dependency(self):
        x = copy.deepcopy(fixture)
        x['nodes'][0]['dependencies'] = []
        with self.assertRaises(ValueError): m.audit(x)

    def test_bad_values(self):
        for bad in (0, -1, False, 2.1, '2', m.MAX_NODES+1):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m.audit({**fixture, 'nodes_per_job': bad})
        x = copy.deepcopy(fixture)
        x['nodes'][0]['eligible'] = 1
        with self.assertRaises(ValueError): m.audit(x)

    def test_duplicate_dependency(self):
        x = copy.deepcopy(fixture)
        x['nodes'][0]['dependencies'].append(x['nodes'][0]['dependencies'][0])
        with self.assertRaises(ValueError): m.audit(x)

    def test_cli(self):
        run = subprocess.run([sys.executable,str(script),str(base/'overlapping-domain-fixture.json')],capture_output=True,text=True)
        self.assertEqual(1, run.returncode)
        self.assertEqual('hold-model',json.loads(run.stdout)['decision'])
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/'bad.json'
            p.write_text('{"nodes_per_job": 2,"nodes_per_job": 3}')
            run = subprocess.run([sys.executable,str(script),str(p)],capture_output=True,text=True)
            self.assertEqual(2, run.returncode)
            self.assertIn('duplicate JSON key',run.stderr)

    def test_independent_oracle(self):
        rng = random.Random(1007)
        def brute(nodes, width):
            groups = [set(combo) for combo in itertools.combinations(range(len(nodes)),width)
                      if len({nodes[i]['pool'] for i in combo})==1]
            def search(pos, used):
                result = 0
                for i in range(pos, len(groups)):
                    if not groups[i] & used:
                        result = max(result, 1+search(i+1, used|groups[i]))
                return result
            return search(0,set())
        for trial in range(250):
            n = rng.randint(1,7)
            width = rng.randint(1,n)
            nodes = [{'id':f'n{i}','pool':f'p{rng.randrange(3)}','eligible':rng.randrange(4)!=0,
                      'dependencies':['all']+[d for d in ('a','b') if rng.randrange(2)]} for i in range(n)]
            known = sorted({d for node in nodes for d in node['dependencies']})
            failed = rng.sample(known, rng.randint(1,len(known)))
            row = {'nodes_per_job':width,'required_groups':1,'nodes':nodes,'scenarios':[{'id':'case','failed_dependencies':failed}]}
            for out in m.audit(row)['scenarios']:
                survivors = [node for node in nodes if node['eligible'] and not set(out['failed_dependencies'])&set(node['dependencies'])]
                self.assertEqual(brute(survivors,width),out['complete_groups'],f'trial {trial} {out}')
                self.assertEqual(len(survivors),out['eligible_nodes'])


if __name__ == '__main__': unittest.main(verbosity=2)
