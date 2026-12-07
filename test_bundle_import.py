import tempfile, unittest
from pathlib import Path
from capture_bundle import capture
from bundle_import import inventory, import_scalar
from scalar_history import read_scalars

class BundleImportTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name); self.src=self.root/'src'; self.src.mkdir(); self.db=self.root/'db.sqlite'; self.z=self.root/'bundle.zip'
    def pack(self, synthetic='true', origin='synthetic'):
        (self.src/'history.csv').write_text('asset,point,timestamp,unit,metric,value,synthetic\nA,H,2026-11-26T10:00:00Z,mm/s,rms,1.2,'+synthetic+'\n')
        (self.src/'other.bin').write_bytes(b'\x00\xff')
        capture(self.src,dict(origin=origin,device_model='demo',software_version='demo',export_operation='demo'),self.z)
    def test_inventory(self):
        self.pack(); self.assertEqual([e['text_kind'] for e in inventory(self.z)['files']],['neutral_scalar_csv','unknown']); self.assertFalse(self.db.exists())
    def test_roundtrip(self):
        self.pack(); r=import_scalar(self.z,'exports/history.csv',self.db); self.assertEqual(r['inserted'],1); self.assertEqual(read_scalars(self.db,True)[0]['value'],1.2); self.assertEqual(import_scalar(self.z,'exports/history.csv',self.db)['inserted'],0)
    def test_origin_mismatch(self):
        self.pack('false'); self.assertRaises(ValueError,import_scalar,self.z,'exports/history.csv',self.db); self.assertFalse(self.db.exists())
    def test_unknown(self):
        self.pack(); self.assertRaises(ValueError,import_scalar,self.z,'exports/other.bin',self.db); self.assertFalse(self.db.exists())
    def test_missing(self):
        self.pack(); self.assertRaises(ValueError,import_scalar,self.z,'exports/missing.csv',self.db)
    def test_original_name_and_audit(self):
        from scalar_audit import verify_scalars
        self.pack(); import_scalar(self.z,'exports/history.csv',self.db)
        self.assertEqual(read_scalars(self.db,True)[0]['source_name'],'exports/history.csv')
        self.assertEqual(verify_scalars(self.db)[0]['status'],'ok')
    def test_duplicate_keeps_first_provenance(self):
        from scalar_history import ingest_scalars
        self.pack(); ingest_scalars(self.db,self.src/'history.csv')
        self.assertEqual(import_scalar(self.z,'exports/history.csv',self.db)['inserted'],0)
        self.assertEqual(read_scalars(self.db,True)[0]['source_name'],'history.csv')
