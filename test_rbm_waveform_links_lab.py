import tempfile
import unittest
from pathlib import Path
from rbm_waveform_links_lab import census

class Links(unittest.TestCase):
    def run_case(self, data, names):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/'a.rbm'; p.write_bytes(data)
            result = census(p, names)
            self.assertEqual(p.read_bytes(), data)
            return result
    def test_single(self):
        self.assertEqual(self.run_case(b'abc A.WFV xyz', ['a.wfv'])['single'], 1)
    def test_multiple(self):
        self.assertEqual(self.run_case(b'a.wfv A.WFV', ['a.wfv'])['multiple'], 1)
    def test_absent(self):
        self.assertEqual(self.run_case(b'abc', ['a.wfv'])['absent'], 1)
    def test_empty(self):
        self.assertEqual(self.run_case(b'', ['a.wfv'])['absent'], 1)
    def test_boundary(self):
        self.assertEqual(self.run_case(b'x'*510+b'a.wfv', ['a.wfv'])['crosses_512_boundary'], 1)
    def test_dedup(self):
        self.assertEqual(self.run_case(b'a.wfv', ['a.wfv','A.WFV'])['unique_names'], 1)
    def test_invalid(self):
        with self.assertRaises(ValueError): self.run_case(b'a', ['../a.wfv'])
    def test_literal(self):
        self.assertEqual(self.run_case(b'aXwfv', ['a.wfv'])['absent'], 1)
