import struct, unittest
from native_symbols_lab import inspect, links


def fixture():
    d=bytearray(0x800)
    def w(off,fmt,*v):struct.pack_into(fmt,d,off,*v)
    d[:2]=b'MZ';w(60,'<I',0x80);d[0x80:0x84]=b'PE\0\0'
    w(0x84,'<HHIIIHH',0x14c,1,0,0,0,224,0)
    opt=0x98;w(opt,'<H',0x10b);w(opt+92,'<I',16)
    w(opt+96,'<IIII',0x1000,0x100,0x1100,40)
    w(opt+224+8,'<IIII',0x600,0x1000,0x600,0x200)
    w(0x210,'<IIIIII',7,1,1,0x1040,0x1044,0x1048)
    w(0x240,'<IIH',0x1300,0x1050,0);d[0x250:0x255]=b'Read\0'
    w(0x300,'<IIIII',0x1140,0,0,0x1130,0x1150)
    d[0x330:0x338]=b'LIB.DLL\0';w(0x340,'<III',0x1160,0x80000003,0)
    d[0x362:0x367]=b'Read\0'
    return d

class NativeTests(unittest.TestCase):
    def test_named(self): self.assertEqual(inspect(fixture())['exports']['Read'],{'ordinal':7,'forwarder':None})
    def test_imports(self): self.assertEqual(inspect(fixture())['imports'],{'lib.dll':['Read','#3']})
    def test_links(self):
        a=inspect(fixture());r=links({'LIB.DLL':a,'source.dll':a});self.assertEqual(r[1]['matched'],['Read']);self.assertEqual(r[1]['unresolved'],['#3'])
    def test_bad_sig(self): self.assertRaises(ValueError,inspect,b'no')
    def test_trunc(self): self.assertRaises(ValueError,inspect,fixture()[:0x400])
    def test_bad_machine(self):
        d=fixture();struct.pack_into('<H',d,0x84,0x8664);self.assertRaises(ValueError,inspect,d)
    def test_bad_ordinal(self):
        d=fixture();struct.pack_into('<H',d,0x248,1);self.assertRaises(ValueError,inspect,d)
    def test_bad_rva(self):
        d=fixture();struct.pack_into('<I',d,0x244,0x800000);self.assertRaises(ValueError,inspect,d)
    def test_forwarder(self):
        d=fixture();struct.pack_into('<I',d,0x240,0x1060);d[0x260:0x26a]=b'OTHER.Foo\0';self.assertEqual(inspect(d)['exports']['Read']['forwarder'],'OTHER.Foo')
    def test_absent(self):
        d=fixture();struct.pack_into('<IIII',d,0x98+96,0,0,0,0);self.assertEqual(inspect(d)['imports'],{});self.assertEqual(inspect(d)['exports'],{})
    def test_missing_import_terminator(self):
        d=fixture();struct.pack_into('<I',d,0x98+108,20);self.assertRaises(ValueError,inspect,d)
