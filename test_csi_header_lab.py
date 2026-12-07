import unittest
from contextlib import closing
import struct
import tempfile
from pathlib import Path
import zipfile
import sqlite3
from csi_header_lab import Header, crc16_reflected
from il_index import build

class HeaderLabTest(unittest.TestCase):
    def test_layout(self):
        h=Header.parse(bytes.fromhex('341203000000fedfffff07000000abcd'))
        self.assertEqual((h.field0,h.payload_length,h.signed_command,h.parameter_or_error,h.fcs),(0x1234,3,-8194,7,0xcdab))
    def test_bounds(self):
        for n in (-1,1048577):
            with self.assertRaises(ValueError): Header.parse(struct.pack('<HiiiH',0,n,8193,0,0))
        with self.assertRaises(ValueError): Header.parse(b'')
    def test_crc_reference(self):
        self.assertEqual(crc16_reflected(b'123456789'),0xbb3d)
        self.assertEqual(crc16_reflected(b''),0)
    def test_variant(self):
        self.assertEqual(crc16_reflected(b'\x7c'),0xe101)
        self.assertEqual(crc16_reflected(b'\x7c', observed_variant=True),0xff01)
    def test_checksum_scope(self):
        raw=struct.pack('<Hiii',0,0,8193,0)
        raw+=struct.pack('<H',crc16_reflected(raw))
        self.assertTrue(Header.parse(raw).checksum_matches(raw))
        bad=raw[:-1]+bytes([raw[-1]^1]); self.assertFalse(Header.parse(bad).checksum_matches(bad))
        other=struct.pack('<HiiiH',0,0,999,0,0); self.assertIsNone(Header.parse(other).checksum_matches(other))
    def test_index(self):
        with tempfile.TemporaryDirectory() as t:
            z=Path(t)/'in.zip'; db=Path(t)/'il.db'
            with zipfile.ZipFile(z,'w') as f:f.writestr('a/code.il.txt','.class Example\n  .method A // token 0x06000001 RVA 0x00002000\n    IL_0000: call Example::B // 0x06000002\n')
            self.assertEqual(build(z,db),dict(assembly=1,**{'class':1,'method':1,'instruction':1}))
            with closing(sqlite3.connect(db)) as c:self.assertEqual(c.execute('select operand,token from instruction').fetchone(),('Example::B','0x06000002'))
            with self.assertRaises(FileExistsError):build(z,db)
