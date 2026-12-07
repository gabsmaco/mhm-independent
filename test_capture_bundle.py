import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from capture_bundle import capture
class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.src=self.root/'orig'; self.src.mkdir(); self.out=self.root/'out.zip'
        self.meta=dict(origin='synthetic',device_model='demo',software_version='demo',export_operation='demo')
        (self.src/'a.bin').write_bytes(b'\x00abc')
    def test_roundtrip(self):
        m=capture(self.src,self.meta,self.out)
        with zipfile.ZipFile(self.out) as z:
            self.assertIsNone(z.testzip()); data=z.read('exports/a.bin'); self.assertEqual(data,b'\x00abc'); self.assertEqual(m,json.loads(z.read('manifest.json'))); self.assertEqual(m['files'][0]['sha256'],hashlib.sha256(data).hexdigest())
        self.assertEqual((self.src/'a.bin').read_bytes(),data)
    def test_no_overwrite(self):
        self.out.write_bytes(b'old')
        with self.assertRaises(FileExistsError): capture(self.src,self.meta,self.out)
        self.assertEqual(self.out.read_bytes(),b'old')
    def test_inside(self):
        with self.assertRaises(ValueError): capture(self.src,self.meta,self.src/'out.zip')
    def test_metadata(self):
        with self.assertRaises(ValueError): capture(self.src,{},self.out)
        self.assertFalse(self.out.exists())
    def test_cleanup(self):
        self.meta['bad']=float('nan')
        with self.assertRaises(ValueError): capture(self.src,self.meta,self.out)
        self.assertFalse(self.out.exists())
