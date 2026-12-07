import unittest
from benchmark import run

class BenchmarkTests(unittest.TestCase):
    def test_small(self):
        r=run(64,3)
        self.assertTrue(r['synthetic']); self.assertEqual(r['records'],3)
        self.assertGreater(r['database_bytes'],0); self.assertGreaterEqual(r['import_seconds'],0)
    def test_limits(self):
        for args in [(3,1),(65537,1),(64,0),(64,101)]:
            with self.assertRaises(ValueError): run(*args)
