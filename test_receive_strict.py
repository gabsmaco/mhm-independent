import unittest, tempfile, zipfile, json, stat
from pathlib import Path
from capture_bundle import capture
from receive_bundle import verify

class StrictReceive(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        root=Path(t.name); src=root/'src'; src.mkdir(); (src/'a').write_bytes(b'abc'); self.path=root/'bundle.zip'
        capture(src,dict(origin='synthetic',device_model='demo',software_version='demo',export_operation='demo'),self.path)
    def rewrite(self, change=lambda m:None, mode=None):
        with zipfile.ZipFile(self.path) as z:
            m=json.loads(z.read('manifest.json')); data=z.read('exports/a')
        change(m)
        with zipfile.ZipFile(self.path,'w') as z:
            z.writestr('manifest.json',json.dumps(m))
            i=zipfile.ZipInfo('exports/a'); i.create_system=3
            if mode is not None: i.external_attr=mode<<16
            z.writestr(i,data)
    def test_boolean_schema(self):
        self.rewrite(lambda m:m.update(schema=True))
        with self.assertRaises(ValueError): verify(self.path)
    def test_nonfinite_metadata(self):
        self.rewrite(lambda m:m['metadata'].update(extra=float('nan')))
        with self.assertRaises(ValueError): verify(self.path)
    def test_special_file(self):
        for mode in (stat.S_IFIFO,stat.S_IFCHR,stat.S_IFSOCK):
            with self.subTest(mode=mode):
                self.rewrite(mode=mode)
                with self.assertRaises(ValueError): verify(self.path)
    def test_regular_file(self):
        self.rewrite(mode=stat.S_IFREG|0o600)
        self.assertEqual(verify(self.path)['files'][0]['size_bytes'],3)
