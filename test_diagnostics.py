from contextlib import closing
import json, sqlite3, tempfile, unittest, zipfile
from pathlib import Path
from diagnostics import collect, export

class DiagnosticsTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.db=self.root/'private_customer.sqlite'
    def test_privacy(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute('CREATE TABLE measurements(secret TEXT)'); c.execute("INSERT INTO measurements VALUES ('SECRET_VALUE')")
            c.execute('CREATE TABLE private_customer (x)')
        out=self.root/'report.zip'; report=export(self.db,out)
        with zipfile.ZipFile(out) as z:
            self.assertEqual(z.namelist(),['diagnostico.json']); raw=z.read('diagnostico.json').decode()
        self.assertEqual(json.loads(raw),report)
        for secret in ('SECRET_VALUE','private_customer',str(self.root)):
            self.assertNotIn(secret,raw)
        self.assertEqual(report['database']['status'],'ok')
    def test_missing(self):
        self.assertEqual(collect(self.db)['database']['status'],'unavailable'); self.assertFalse(self.db.exists())
    def test_invalid(self):
        self.db.write_bytes(b'not a database'); self.assertEqual(collect(self.db)['database']['status'],'unavailable')
    def test_no_overwrite(self):
        out=self.root/'report.zip'; out.write_bytes(b'original')
        with self.assertRaises(FileExistsError): export(self.db,out)
        self.assertEqual(out.read_bytes(),b'original')
