import tempfile, unittest
from pathlib import Path
from capture_bundle import capture
from receive_bundle import verify

class CaptureLimits(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root=Path(t.name); self.src=self.root/'src'; self.src.mkdir()
        (self.src/'a').write_bytes(b'abc'); self.out=self.root/'out.zip'
        self.meta=dict(origin='synthetic',device_model='demo',software_version='demo',export_operation='demo')
    def test_count(self):
        (self.src/'b').write_bytes(b'x')
        with self.assertRaises(ValueError): capture(self.src,self.meta,self.out,max_files=1)
        self.assertFalse(self.out.exists())
    def test_size(self):
        with self.assertRaises(ValueError): capture(self.src,self.meta,self.out,max_bytes=2)
        self.assertFalse(self.out.exists())
    def test_manifest_rollback_retry(self):
        with self.assertRaises(ValueError): capture(self.src,self.meta,self.out,max_bytes=3)
        self.assertFalse(self.out.exists())
        capture(self.src,self.meta,self.out,max_bytes=4096)
        self.assertEqual(len(verify(self.out,max_bytes=4096)['files']),1)
    def test_existing_preserved(self):
        self.out.write_bytes(b'original')
        with self.assertRaises(FileExistsError): capture(self.src,self.meta,self.out)
        self.assertEqual(self.out.read_bytes(),b'original')
