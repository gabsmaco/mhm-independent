import io
import unittest
from jet_schema_lab import definition, inspect_schema, PAGE


def header(version=0):
    p=bytearray(PAGE);p[4:19]=b'Standard Jet DB';p[20:24]=version.to_bytes(4,'little');return p


def tdef(n=2, nxt=0, kind=78, real=0):
    p=bytearray(PAGE);p[:2]=b'\x02\x01';p[4:8]=nxt.to_bytes(4,'little')
    p[8:12]=(43+18*n+8*real).to_bytes(4,'little');p[12:16]=(17).to_bytes(4,'little')
    p[20]=kind;p[21:23]=n.to_bytes(2,'little');p[25:27]=n.to_bytes(2,'little');p[31:35]=real.to_bytes(4,'little')
    for i in range(n):
        off=43+8*real+18*i
        if off<PAGE:p[off]=6
    return p

class SchemaTests(unittest.TestCase):
    def test_counts(self):
        d=definition({1:tdef()},1);self.assertEqual(d['columns'],2);self.assertEqual(d['declared_rows'],17);self.assertEqual(d['types'],{'float32':2})
    def test_indexes(self):
        d=definition({1:tdef(real=2)},1);self.assertEqual(d['types'],{'float32':2});self.assertEqual(d['physical_indexes'],2)
    def test_owner_and_privacy(self):
        row=bytearray(PAGE);row[:2]=b'\x01\x01';row[4]=1;row[100:107]=b'SECRETO'
        d=inspect_schema(io.BytesIO(header()+tdef()+row));self.assertEqual(d['counts']['owner_pages_matched'],1);self.assertNotIn('SECRETO',str(d))
    def test_missing_chain(self):
        with self.assertRaises(ValueError):definition({1:tdef(nxt=9)},1)
    def test_cycle(self):
        with self.assertRaises(ValueError):definition({1:tdef(nxt=1)},1)
    def test_multpage(self):
        p=tdef(n=112,nxt=2);q=bytearray(PAGE);q[:2]=b'\x02\x01';q[11]=6
        d=definition({1:p,2:q},1);self.assertEqual(d['chain_pages'],2);self.assertEqual(sum(d['types'].values()),112)
        s=inspect_schema(io.BytesIO(header()+p+q));self.assertEqual(s['counts']['root_candidates'],1)
    def test_bad_kind(self):
        with self.assertRaises(ValueError):definition({1:tdef(kind=0)},1)
    def test_bounds(self):
        p=tdef();p[8:12]=(35).to_bytes(4,'little')
        with self.assertRaises(ValueError):definition({1:p},1)
    def test_unsupported(self):
        self.assertEqual(inspect_schema(io.BytesIO(header(1)))['status'],'unsupported_version')
    def test_truncation(self):
        d=inspect_schema(io.BytesIO(header()+tdef()+b'abc'));self.assertEqual(d['counts']['partial_bytes'],3)
    def test_orphan_cycle(self):
        d=inspect_schema(io.BytesIO(header()+tdef(nxt=1)));self.assertEqual(d['counts']['unclassified_tdef_pages'],1)
