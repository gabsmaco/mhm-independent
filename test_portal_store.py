from contextlib import closing
import sqlite3, tempfile, unittest
from pathlib import Path
from portal.store import create, lookup

class PortalStore(unittest.TestCase):
    def test_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'tickets.db'
            p,t=create(db,'Pessoa ficticia','0.29.0','importacao','Erro sintetico')
            self.assertEqual(lookup(db,p,t)['status'],'aberto')
            self.assertIsNone(lookup(db,p,'wrong'))
            self.assertIsNone(lookup(db,"' OR 1=1 --",t))
            self.assertNotIn('name',lookup(db,p,t))
            with closing(sqlite3.connect(db)) as c, c:
                self.assertNotEqual(c.execute('SELECT token_hash FROM tickets').fetchone()[0],t)
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'tickets.db'
            with self.assertRaises(sqlite3.IntegrityError): create(db,' ','v','outro','x')
            with closing(sqlite3.connect(db)) as c, c:
                self.assertEqual(c.execute('SELECT count(*) FROM tickets').fetchone()[0],0)
