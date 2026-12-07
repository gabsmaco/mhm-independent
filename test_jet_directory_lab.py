import io
import unittest
from jet_directory_lab import row_directory, inspect_directory


def page(version=0, slots=(2000, 1900), owner=1):
    size, off = {0:(2048,8),1:(4096,12)}[version]
    p = bytearray(size)
    p[:2] = b'\x01\x01'
    p[4:8] = owner.to_bytes(4,'little')
    p[off:off+2] = len(slots).to_bytes(2,'little')
    for i,v in enumerate(slots):
        p[off+2+2*i:off+4+2*i] = v.to_bytes(2,'little')
    return p


def db(version, pages, tail=b''):
    size = {0:2048,1:4096}[version]
    header = bytearray(size)
    header[4:19] = b'Standard Jet DB'
    header[20:24] = version.to_bytes(4,'little')
    return io.BytesIO(header + b''.join(pages) + tail)


class TestJetDirectory(unittest.TestCase):
    def test_normal(self):
        r = row_directory(page(),0)
        self.assertEqual((r['slots'],r['ordinary'],r['invalid_offsets']), (2,2,0))
    def test_flags(self):
        r = row_directory(page(slots=(2000|0x8000,1900|0xc000,1800|0x2000)),0)
        self.assertEqual((r['deleted_flag'],r['overflow_flag'],r['unusual_flag']), (2,1,1))
    def test_bad_offset(self):
        r = row_directory(page(slots=(2,2050)),0)
        self.assertEqual(r['invalid_offsets'],2)
    def test_non_descending(self):
        self.assertEqual(row_directory(page(slots=(100,200)),0)['non_descending'],1)
    def test_oversized(self):
        p = page(); p[8:10] = b'\xff\xff'
        with self.assertRaises(ValueError): row_directory(p,0)
    def test_wrong_page(self):
        with self.assertRaises(ValueError): row_directory(bytes(2048),0)
    def test_jet4(self):
        self.assertEqual(row_directory(page(1, (4000,3900)),1)['slots'],2)
    def test_owner(self):
        t = bytearray(2048); t[0]=2
        r = inspect_directory(db(0,[t,page(),page(owner=99),page(owner=0)]))['counts']
        self.assertEqual((r['owner_tdef_candidates'],r['owner_out_of_range'],r['owner_other']), (1,1,1))
    def test_lval_and_tail(self):
        p = page(); p[4:8]=b'LVAL'
        r = inspect_directory(db(0,[p],b'abc'))['counts']
        self.assertEqual((r['lval_candidates'],r['directories_parsed'],r['partial_bytes']), (1,0,3))
    def test_privacy(self):
        p=page(); p[100:112]=b'CLIENTSECRET'
        r=inspect_directory(db(0,[p]))
        self.assertNotIn('CLIENTSECRET',str(r))
    def test_unknown(self):
        self.assertEqual(inspect_directory(io.BytesIO(b'abc')),{'status':'unrecognized'})
