from contextlib import closing
import unittest, tempfile, sqlite3
from pathlib import Path
from mhm import ingest
from audit import verify
class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'db.sqlite';self.p=Path(self.tmp.name)/'wave.csv';self.p.write_text('value\n1\n0\n-1\n0\n')
    def ingest(self): return ingest(self.db,self.p,'A','H',4,'mm/s','2026-11-25T12:00:00Z',True)
    def test_duplicate_events(self):
        self.ingest();self.ingest();self.assertEqual(verify(self.db),[dict(id=1,status='ok',events=2)])
    def test_tamper(self):
        self.ingest()
        with closing(sqlite3.connect(self.db)) as c, c:c.execute('UPDATE measurements SET waveform=?',(b'changed',))
        self.assertEqual(verify(self.db)[0]['status'],'mismatch')
    def test_legacy(self):
        self.ingest()
        with closing(sqlite3.connect(self.db)) as c, c:c.execute('DROP TABLE import_audit')
        self.assertEqual(verify(self.db)[0]['status'],'legacy_untracked')
    def test_atomic(self):
        self.ingest()
        with closing(sqlite3.connect(self.db)) as c, c:c.execute("CREATE TRIGGER reject BEFORE INSERT ON import_audit BEGIN SELECT RAISE(ABORT,'reject'); END")
        self.p.write_text('value\n2\n0\n-2\n0\n')
        with self.assertRaises(sqlite3.IntegrityError):self.ingest()
        self.assertEqual(len(verify(self.db)),1)
