from contextlib import closing
import unittest,tempfile,sqlite3,shutil
from pathlib import Path
from capture_bundle import capture
from bundle_import import inventory,import_waveform
from dashboard import render
class WaveformBundle(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); p=Path(t.name); src=p/'src'; src.mkdir(); self.db=p/'db'; self.z=p/'capture.zip'
        shutil.copy(Path(__file__).with_name('amostra_sintetica.csv'),src/'signal.csv')
        capture(src,dict(origin='synthetic',device_model='demo',software_version='demo',export_operation='demo'),self.z)
    def run_import(self,fs=1024):
        return import_waveform(self.z,'exports/signal.csv',self.db,'DEMO','H',fs,'mm/s','2026-11-26T12:00:00Z')
    def test_flow(self):
        self.assertEqual(inventory(self.z)['files'][0]['text_kind'],'neutral_waveform_csv'); r=self.run_import(); self.assertAlmostEqual(r['metrics']['dominant_hz'],50); self.assertEqual(r['id'],self.run_import()['id']); self.assertIn('DEMO / H',render(self.db,True))
        with closing(sqlite3.connect(self.db)) as c, c:
            self.assertEqual(c.execute('select source_name,synthetic from import_audit').fetchone(),('exports/signal.csv',1))
    def test_invalid_rate(self):
        with self.assertRaises(ValueError): self.run_import(0)
        self.assertFalse(self.db.exists())
    def test_missing(self):
        with self.assertRaises(ValueError): import_waveform(self.z,'exports/no.csv',self.db,'A','H',1024,'mm/s','2026-11-26T12:00:00Z')
