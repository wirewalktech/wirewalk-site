#!/usr/bin/env python3
import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "assets/lab-tools/workflow-critical-path-audit.py"
FIXTURE = PROGRAM.with_name("workflow-critical-path-fixture.json")
spec = importlib.util.spec_from_file_location("critical_path", PROGRAM)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Tests(unittest.TestCase):
    def test_fixture(self):
        result = mod.audit(json.loads(FIXTURE.read_text()))
        self.assertEqual(result["status"], "hold")
        self.assertEqual(result["dependency_only_makespan_ms"], 12000)
        self.assertEqual(result["deadline_margin_ms"], -1000)
        self.assertEqual(result["one_critical_path"], ["stage", "solve-a", "validate", "export"])
        self.assertEqual([t["total_float_ms"] for t in result["tasks"] if t["id"] == "solve-b"], [3000])

    def test_independent_and_tied(self):
        d = {"revision": "x", "deadline_ms": 4, "tasks": [
            {"id": "b", "duration_ms": 4, "after": []},
            {"id": "a", "duration_ms": 4, "after": []}]}
        r = mod.audit(d)
        self.assertEqual(r["status"], "eligible_for_review")
        self.assertEqual(r["one_critical_path"], ["a"])
        self.assertEqual([x["total_float_ms"] for x in r["tasks"]], [0, 0])

    def test_invalid(self):
        original = json.loads(FIXTURE.read_text())
        changes = [
            lambda d: d["tasks"][0].update(after=["export"]),
            lambda d: d["tasks"][0].update(after=["missing"]),
            lambda d: d["tasks"][0].update(after=["stage"]),
            lambda d: d["tasks"][3].update(after=["solve-a", "solve-a"]),
            lambda d: d["tasks"][0].update(duration_ms=True),
            lambda d: d["tasks"][0].update(duration_ms=0),
            lambda d: d["tasks"][0].update(duration_ms=mod.MAX_TIME),
            lambda d: d["tasks"][1].update(id="stage"),
            lambda d: d.update(unexpected=3),
        ]
        for change in changes:
            with self.subTest(change=change):
                d = json.loads(json.dumps(original))
                change(d)
                with self.assertRaises(ValueError):
                    mod.audit(d)

    def test_long_chain(self):
        tasks = [{"id": str(i), "duration_ms": 1, "after": [str(i-1)] if i else []}
                 for i in range(mod.MAX_TASKS)]
        result = mod.audit({"revision": "chain", "deadline_ms": len(tasks), "tasks": tasks})
        self.assertEqual(result["dependency_only_makespan_ms"], len(tasks))
        self.assertEqual(len(result["one_critical_path"]), len(tasks))

    def test_random_oracle(self):
        rng = random.Random(73120)
        for _ in range(500):
            n = rng.randint(1, 9)
            times = [rng.randrange(1, 11) for _ in range(n)]
            edges = [(a, b) for b in range(n) for a in range(b) if rng.random() < 0.3]
            tasks = [{"id": str(i), "duration_ms": times[i],
                      "after": [str(a) for a, b in edges if b == i]} for i in range(n)]
            # Independently enumerate every source-to-sink path, including disconnected nodes.
            all_paths = []
            def walk(path):
                nxt = [b for a, b in edges if a == path[-1]]
                if not nxt:
                    all_paths.append(path)
                for b in nxt:
                    walk(path + [b])
            for i in range(n):
                if not any(b == i for a, b in edges):
                    walk([i])
            lengths = [sum(times[i] for i in path) for path in all_paths]
            longest = max(lengths)
            rng.shuffle(tasks)
            result = mod.audit({"revision": "random", "deadline_ms": longest, "tasks": tasks})
            self.assertEqual(result["dependency_only_makespan_ms"], longest)
            self.assertEqual(sum(times[int(x)] for x in result["one_critical_path"]), longest)
            for task in result["tasks"]:
                i = int(task["id"])
                self.assertEqual(task["total_float_ms"], longest - max(
                    length for path, length in zip(all_paths, lengths) if i in path))

    def test_cli(self):
        p = subprocess.run([sys.executable, PROGRAM, FIXTURE], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout)["status"], "hold")
        self.assertEqual(p.stderr, "")
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "input.json"
            for raw in ('{"revision":"a","revision":"b"}', "[" * 10000, " " * (mod.LIMIT+1)):
                f.write_text(raw)
                p = subprocess.run([sys.executable, PROGRAM, f], capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertFalse(p.stdout)
            data = json.loads(FIXTURE.read_text())
            data["deadline_ms"] = 12000
            f.write_text(json.dumps(data))
            p = subprocess.run([sys.executable, PROGRAM, f], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
