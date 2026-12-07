import unittest, tempfile, hashlib
from pathlib import Path
from inspect_export import inventory, inspect_file
class InventoryTests(unittest.TestCase):
    def test_neutral(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'wave.csv'; raw=b'value\n1\n2\n'; p.write_bytes(raw)
            r=inspect_file(p); self.assertEqual(r['kind'],'neutral_csv_candidate'); self.assertEqual(r['sha256'],hashlib.sha256(raw).hexdigest()); self.assertEqual(p.read_bytes(),raw)
    def test_binary(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'sample.bin'; p.write_bytes(b'\x00\xff\x10'); self.assertEqual(inspect_file(p)['kind'],'unknown')
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'sub'; p.mkdir(); (p/'a').write_bytes(b'SQLite format 3\x00'); r=inventory(d); self.assertEqual(r[0]['relative_path'],'sub/a'); self.assertEqual(r[0]['kind'],'sqlite_signature')
    def test_large_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'large'; raw=b'\xff'*2000000; p.write_bytes(raw); self.assertEqual(inspect_file(p)['sha256'],hashlib.sha256(raw).hexdigest())
