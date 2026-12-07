import sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from mhm import ingest
from migration import migrate
from audit import verify

class MigrationTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root=Path(t.name); self.db=self.root/'original.sqlite'; self.out=self.root/'new.sqlite'
        wave=self.root/'wave.csv'; wave.write_text('value\n0\n1\n0\n-1\n')
        ingest(self.db,wave,'A','H',4,'mm/s','2026-11-25T12:00:00-03:00',True)
    def test_copy_and_repeat(self):
        before=self.db.read_bytes(); migrate(self.db,self.out)
        self.assertEqual(before,self.db.read_bytes()); self.assertEqual(verify(self.db),verify(self.out))
        again=self.root/'again.sqlite'; migrate(self.out,again)
        with closing(sqlite3.connect(again)) as c:
            self.assertEqual(c.execute('PRAGMA user_version').fetchone(),(1,))
            self.assertIn('mhm_measurements_history_v1',[r[1] for r in c.execute('PRAGMA index_list(measurements)')])
    def test_future_version(self):
        with closing(sqlite3.connect(self.db)) as c, c: c.execute('PRAGMA user_version=99')
        before=self.db.read_bytes()
        with self.assertRaises(ValueError): migrate(self.db,self.out)
        self.assertFalse(self.out.exists()); self.assertEqual(before,self.db.read_bytes())
    def test_publication_failure(self):
        before=self.db.read_bytes()
        # snapshot uses os.link too; allow its first publication, fail the second.
        import os
        real=os.link
        def link(src,dst):
            if Path(dst)==self.out: raise OSError('simulated')
            return real(src,dst)
        with patch('migration.os.link',side_effect=link), self.assertRaises(OSError): migrate(self.db,self.out)
        self.assertFalse(self.out.exists()); self.assertEqual(before,self.db.read_bytes()); self.assertFalse(list(self.root.glob('.mhm-migrate-*')))
    def test_no_overwrite(self):
        self.out.write_bytes(b'keep')
        with self.assertRaises(FileExistsError): migrate(self.db,self.out)
        self.assertEqual(self.out.read_bytes(),b'keep')
