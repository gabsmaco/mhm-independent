from contextlib import closing
import unittest, tempfile, json, sqlite3
from pathlib import Path
from route_store import import_route,list_routes,export_saved
from routes import load_route

class RouteStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'db.sqlite'; self.src=Path(__file__).with_name('rota_sintetica.csv')
    def test_roundtrip(self):
        i=import_route(self.db,self.src,'Demo'); out=self.db.with_suffix('.json')
        export_saved(self.db,i,out)
        self.assertEqual(json.loads(out.read_text()),load_route(self.src))
        with self.assertRaises(FileExistsError): export_saved(self.db,i,out)
    def test_duplicate(self):
        self.assertEqual(import_route(self.db,self.src,'Demo'),import_route(self.db,self.src,'Demo'))
        self.assertEqual(len(list_routes(self.db)),1)
    def test_invalid_no_write(self):
        bad=self.db.with_suffix('.csv'); bad.write_text('bad')
        with self.assertRaises(ValueError): import_route(self.db,bad,'Demo')
        self.assertFalse(self.db.exists())
    def test_existing_database(self):
        with closing(sqlite3.connect(self.db)) as c, c: c.execute('CREATE TABLE unrelated (x)'); c.execute('INSERT INTO unrelated VALUES (7)')
        self.assertEqual(list_routes(self.db),[])
        import_route(self.db,self.src,'Demo')
        with closing(sqlite3.connect(self.db)) as c, c: self.assertEqual(c.execute('SELECT x FROM unrelated').fetchone(),(7,))
