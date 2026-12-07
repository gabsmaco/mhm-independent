import sqlite3, tempfile, unittest, os
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from scalar_history import ingest_scalars, read_scalars
from scalar_audit import verify_scalars
from scalar_migration import migrate_scalars

class ScalarMigrationTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root=Path(t.name); self.db=self.root/'old.db'; self.out=self.root/'new.db'
        csv=self.root/'data.csv'; csv.write_text('asset,point,timestamp,unit,metric,value,synthetic\nA,H,2026-11-25T12:00:00Z,mm/s,rms,2,true\n')
        ingest_scalars(self.db,csv)
    def test_copy_repeat(self):
        before=self.db.read_bytes(); migrate_scalars(self.db,self.out)
        self.assertEqual(before,self.db.read_bytes())
        self.assertEqual(read_scalars(self.db,True),read_scalars(self.out,True))
        self.assertEqual(verify_scalars(self.db),verify_scalars(self.out))
        again=self.root/'again.db'; migrate_scalars(self.out,again)
        with closing(sqlite3.connect(again)) as c:
            self.assertEqual(c.execute('PRAGMA user_version').fetchone(),(1,))
            self.assertIn('mhm_scalar_history_v1',[r[1] for r in c.execute('PRAGMA index_list(scalar_history)')])
    def test_tamper(self):
        with closing(sqlite3.connect(self.db)) as c,c: c.execute('UPDATE scalar_history SET value=9')
        before=self.db.read_bytes()
        with self.assertRaises(ValueError): migrate_scalars(self.db,self.out)
        self.assertFalse(self.out.exists()); self.assertEqual(before,self.db.read_bytes())
    def test_future(self):
        with closing(sqlite3.connect(self.db)) as c,c: c.execute('PRAGMA user_version=99')
        with self.assertRaises(ValueError): migrate_scalars(self.db,self.out)
        self.assertFalse(self.out.exists())
    def test_failure_retry(self):
        before=self.db.read_bytes(); real=os.link
        def link(src,dst):
            if Path(dst)==self.out: raise OSError('simulated')
            return real(src,dst)
        with patch('scalar_migration.os.link',side_effect=link), self.assertRaises(OSError): migrate_scalars(self.db,self.out)
        self.assertFalse(self.out.exists()); self.assertEqual(before,self.db.read_bytes()); self.assertFalse(list(self.root.glob('.mhm-scalar-*')))
        migrate_scalars(self.db,self.out)
        with self.assertRaises(FileExistsError): migrate_scalars(self.db,self.out)
    def test_mixed(self):
        with closing(sqlite3.connect(self.db)) as c,c: c.execute('CREATE TABLE measurements(id INTEGER)')
        with self.assertRaises(ValueError): migrate_scalars(self.db,self.out)
        self.assertFalse(self.out.exists())
