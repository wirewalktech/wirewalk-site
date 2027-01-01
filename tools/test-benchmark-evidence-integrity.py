#!/usr/bin/env python3
import importlib.util
from pathlib import Path
import tempfile
import unittest

path = Path(__file__).resolve().parents[1] / "assets/lab-tools/benchmark-evidence-integrity.py"
spec = importlib.util.spec_from_file_location("integrity", path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "a.txt").write_bytes(b"abc")
        (self.root / "logs").mkdir()
        (self.root / "logs/b.txt").write_bytes(b"")

    def tearDown(self):
        self.tmp.cleanup()

    def test_sha256_known_answer(self):
        self.assertEqual(m.seal(self.root, ["a.txt"])["files"][0]["sha256"],
                         "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_relocation_and_order(self):
        d = m.seal(self.root, ["logs/b.txt", "a.txt"])
        self.assertEqual(d, m.seal(self.root, ["a.txt", "logs/b.txt"]))
        self.assertTrue(m.check(self.root, d)["all_match"])

    def test_same_size_mutation(self):
        d = m.seal(self.root, ["a.txt"])
        (self.root / "a.txt").write_bytes(b"abd")
        self.assertEqual(m.check(self.root, d)["results"][0]["status"], "changed")

    def test_missing(self):
        d = m.seal(self.root, ["a.txt"])
        (self.root / "a.txt").unlink()
        self.assertEqual(m.check(self.root, d)["results"][0]["status"], "missing")

    def test_reject_paths(self):
        for bad in ["../a.txt", "./a.txt", "/a.txt", "logs//b.txt", "C:/a.txt", "\\a.txt", "logs/../a.txt", "a.txt\n"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m.seal(self.root, [bad])

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            m.seal(self.root, ["a.txt", "a.txt"])

    def test_symlinks(self):
        (self.root / "alias").symlink_to(self.root / "logs", target_is_directory=True)
        (self.root / "filelink").symlink_to(self.root / "a.txt")
        for name in ["alias/b.txt", "filelink"]:
            with self.assertRaises(ValueError):
                m.seal(self.root, [name])

    def test_reject_directory(self):
        with self.assertRaises(ValueError):
            m.seal(self.root, ["logs"])

    def test_tampered_inventory(self):
        d = m.seal(self.root, ["a.txt"])
        d["files"][0]["sha256"] = "x"
        with self.assertRaises(ValueError):
            m.check(self.root, d)

    def test_empty_inventory(self):
        with self.assertRaises(ValueError):
            m.check(self.root, {"schema": m.SCHEMA, "files": []})

if __name__ == "__main__":
    unittest.main()
