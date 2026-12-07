from contextlib import closing
import tempfile, unittest, sqlite3
from pathlib import Path
from backup import snapshot
from mhm import ingest
class BackupTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name); self.db=self.root/'db.sqlite'; self.out=self.root/'copy.sqlite'; self.wave=self.root/'wave.csv'; self.wave.write_text('value\n0\n1\n0\n-1\n'); ingest(self.db,self.wave,'A','H',4,'mm/s','2026-11-25T12:00:00-03:00',True)
    def test_snapshot(self):
        snapshot(self.db,self.out)
        with closing(sqlite3.connect(self.out)) as c, c: self.assertEqual(c.execute('select count(*) from measurements').fetchone()[0],1)
    def test_no_overwrite(self):
        self.out.write_bytes(b'keep'); self.assertRaises(FileExistsError,snapshot,self.db,self.out); self.assertEqual(self.out.read_bytes(),b'keep')
    def test_missing(self):
        self.assertRaises(FileNotFoundError,snapshot,self.root/'missing',self.out); self.assertFalse(self.out.exists())
    def test_invalid(self):
        bad=self.root/'bad'; bad.write_bytes(b'invalid'); self.assertRaises(sqlite3.DatabaseError,snapshot,bad,self.out); self.assertFalse(self.out.exists()); self.assertFalse(list(self.root.glob('.mhm-backup-*')))
    def test_restore_to_new_file(self):
        snapshot(self.db,self.out)
        restored=self.root/'restored.sqlite'
        snapshot(self.out,restored)
        from contextlib import closing
        with closing(sqlite3.connect(restored)) as c:
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone(),('ok',))
            self.assertEqual(c.execute('select count(*) from measurements').fetchone()[0],1)
        self.assertTrue(self.db.exists())
