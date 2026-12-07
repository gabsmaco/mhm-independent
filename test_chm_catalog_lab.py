import struct, unittest
from chm_catalog_lab import catalog, encint, Entry

def fixture():
    # Synthetic ITSF v3, one PMGL, one uncompressed topic.
    data=bytearray(96+84+128+4)
    data[:4]=b'ITSF'; struct.pack_into('<II',data,4,3,96)
    struct.pack_into('<QQQ',data,72,96,212,308)
    p=96; data[p:p+4]=b'ITSP'
    struct.pack_into('<II',data,p+4,1,84)
    struct.pack_into('<I',data,p+16,128)
    struct.pack_into('<III',data,p+32,0,0,0xffffffff)
    struct.pack_into('<I',data,p+44,1)
    p+=84; data[p:p+4]=b'PMGL'
    entry=b'\x06/a.htm\x00\x00\x04'
    struct.pack_into('<I',data,p+4,128-20-len(entry))
    data[p+20:p+20+len(entry)]=entry
    struct.pack_into('<H',data,p+126,1)
    data[-4:]=b'TEST'
    return data

class ChmCatalog(unittest.TestCase):
    def test_entry(self): self.assertEqual(catalog(fixture()),[Entry('/a.htm',0,0,4)])
    def test_encint(self): self.assertEqual(encint(b'\x81\x00',0,2),(128,2))
    def test_encint_truncated(self):
        with self.assertRaises(ValueError): encint(b'\x81',0,1)
    def test_encint_overlong(self):
        with self.assertRaises(ValueError): encint(b'\x81'*10,0,10)
    def test_signature(self):
        d=fixture(); d[0]=0
        with self.assertRaises(ValueError): catalog(d)
    def test_truncation(self):
        with self.assertRaises(ValueError): catalog(fixture()[:-1])
    def test_directory_count(self):
        d=fixture(); struct.pack_into('<I',d,96+44,100)
        with self.assertRaises(ValueError): catalog(d)
    def test_bad_chunk(self):
        d=fixture(); d[180]=0
        with self.assertRaises(ValueError): catalog(d)
    def test_bad_quickref(self):
        d=fixture(); struct.pack_into('<I',d,184,1)
        with self.assertRaises(ValueError): catalog(d)
    def test_count_mismatch(self):
        d=fixture(); struct.pack_into('<H',d,306,2)
        with self.assertRaises(ValueError): catalog(d)
    def test_no_decode_compressed(self):
        d=fixture(); d[207]=1; d[209]=127
        self.assertEqual(catalog(d),[Entry('/a.htm',1,0,127)])
