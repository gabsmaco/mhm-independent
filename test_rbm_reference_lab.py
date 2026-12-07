import json
import struct
import tempfile
import unittest
from pathlib import Path
from rbm_reference_lab import inventory, waveform_probe

class ReferenceLabTests(unittest.TestCase):
    def test_little(self):
        self.assertEqual(waveform_probe(struct.pack('<100h', *range(100))), 'little_candidate')
    def test_big(self):
        self.assertEqual(waveform_probe(struct.pack('>100h', *range(100))), 'big_candidate')
    def test_constant(self):
        self.assertEqual(waveform_probe(b'\x00'*200), 'inconclusive')
    def test_odd(self):
        self.assertEqual(waveform_probe(b'abc'), 'inconclusive')
    def test_short(self):
        self.assertEqual(waveform_probe(b'\x01\x02'), 'inconclusive')
    def test_inventory_privacy_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'private_customer.mdb'; b=root/'demo.mdb'; c=root/'other.dbz'
            a.write_bytes(b'\x00'*4+b'Standard Jet DB'+b'secret'); b.write_bytes(a.read_bytes()); c.write_bytes(b'other')
            report=inventory([a,c],[b]); out=json.dumps(report)
            self.assertEqual(report['by_extension']['.mdb']['matches_reference'],1)
            self.assertEqual(report['by_extension']['.mdb']['jet_signature'],1)
            self.assertEqual(report['by_extension']['.dbz']['matches_reference'],0)
            for s in ('private_customer','secret',str(root),'demo.mdb'):
                self.assertNotIn(s,out)
    def test_excludes_unrelated(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'private.txt'; p.write_text('example'); self.assertEqual(inventory([p])['by_extension'],{})
