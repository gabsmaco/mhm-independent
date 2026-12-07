from contextlib import closing
import unittest, tempfile, sqlite3, json
from pathlib import Path
from app import export_audit, snapshot, import_measurement
class MaintenanceTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.p=Path(t.name)
        self.db=self.p/'db.sqlite'; self.out=self.p/'audit.json'; wave=self.p/'wave.csv'
        wave.write_text('value\n0\n1\n0\n-1\n')
        import_measurement(self.db,wave,'A','H',4,'mm/s','2026-11-25T12:00:00Z',True)
    def test_backup_then_audit(self):
        copy=self.p/'copy.sqlite'; snapshot(self.db,copy)
        self.assertEqual(export_audit(copy,self.out),{'ok':1})
        self.assertEqual(json.loads(self.out.read_text())['records'][0]['status'],'ok')
    def test_warning_status(self):
        with closing(sqlite3.connect(self.db)) as c, c: c.execute('UPDATE measurements SET waveform=?',(b'changed',))
        self.assertEqual(export_audit(self.db,self.out),{'mismatch':1})
    def test_no_overwrite(self):
        self.out.write_text('keep')
        with self.assertRaises(FileExistsError): export_audit(self.db,self.out)
        self.assertEqual(self.out.read_text(),'keep')
    def test_missing_db(self):
        with self.assertRaises(sqlite3.Error): export_audit(self.p/'missing.sqlite',self.out)
        self.assertFalse(self.out.exists())
