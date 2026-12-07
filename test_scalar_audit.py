import unittest,tempfile,sqlite3,json
from pathlib import Path
from contextlib import closing
from scalar_history import ingest_scalars
from scalar_audit import verify_scalars
from app_core import export_audit
class ScalarAuditTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.db=Path(t.name)/'db';self.src=Path(t.name)/'sample.csv';self.src.write_text('asset,point,timestamp,unit,metric,value,synthetic\nA,H,2026-11-25T12:00:00Z,mm/s,rms,2,true\n');ingest_scalars(self.db,self.src)
    def change(self,sql):
        with closing(sqlite3.connect(self.db)) as c,c: c.execute(sql)
    def status(self): return [r['status'] for r in verify_scalars(self.db)]
    def test_ok_and_duplicate(self):
        self.assertEqual(ingest_scalars(self.db,self.src)['inserted'],0);self.assertEqual(self.status(),['ok'])
    def test_modified(self):
        self.change('UPDATE scalar_history SET value=3');ingest_scalars(self.db,self.src);self.assertEqual(self.status(),['mismatch'])
    def test_deleted(self):
        self.change('DELETE FROM scalar_history');self.assertEqual(self.status(),['orphan'])
    def test_legacy(self):
        self.change('DROP TABLE scalar_audit');ingest_scalars(self.db,self.src);self.assertEqual(self.status(),['legacy_untracked'])
    def test_gui_export(self):
        out=self.db.with_suffix('.json');self.assertEqual(export_audit(self.db,out),{'ok':1});self.assertEqual(json.loads(out.read_text())['records'][0]['kind'],'scalar')
    def test_rollback(self):
        self.change('CREATE TRIGGER reject_audit BEFORE INSERT ON scalar_audit BEGIN SELECT RAISE(ABORT,\'reject\'); END');self.src.write_text(self.src.read_text().replace(',2,true',',3,true'));self.assertRaises(sqlite3.IntegrityError,ingest_scalars,self.db,self.src);self.assertEqual(self.status(),['ok'])
