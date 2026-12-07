import unittest, tempfile, zipfile, json
from pathlib import Path
from capture_bundle import capture
from receive_bundle import verify

class ReceiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name); src=self.root/'src'; src.mkdir(); (src/'a.bin').write_bytes(b'PK\x03\x04demo'); self.z=self.root/'a.zip'; capture(src,dict(origin='synthetic',device_model='demo',software_version='demo',export_operation='demo'),self.z)
    def rewrite(self, change):
        with zipfile.ZipFile(self.z) as z: data={n:z.read(n) for n in z.namelist()}
        change(data)
        with zipfile.ZipFile(self.z,'w') as z:
            for n,b in data.items(): z.writestr(n,b)
    def test_roundtrip(self):
        r=verify(self.z); self.assertEqual(r['metadata']['origin'],'synthetic'); self.assertEqual(r['files'][0]['kind'],'zip_signature')
    def test_tamper(self):
        self.rewrite(lambda d:d.update({'exports/a.bin':b'PK\x03\x04evil'}))
        with self.assertRaises(ValueError): verify(self.z)
    def test_extra(self):
        self.rewrite(lambda d:d.update({'extra':b'x'}))
        with self.assertRaises(ValueError): verify(self.z)
    def test_limit(self):
        with self.assertRaises(ValueError): verify(self.z,max_bytes=1)
    def test_traversal(self):
        def change(d):
            m=json.loads(d['manifest.json']); m['files'][0]['path']='exports/../a.bin'; d['manifest.json']=json.dumps(m); d['exports/../a.bin']=d.pop('exports/a.bin')
        self.rewrite(change)
        with self.assertRaises(ValueError): verify(self.z)
