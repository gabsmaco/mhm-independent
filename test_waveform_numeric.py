import tempfile, unittest, sqlite3
from pathlib import Path
from mhm import analyze, ingest

class NumericSafety(unittest.TestCase):
    def test_overflow(self):
        for values, rate in [([1e308,-1e308]*2, 1024), ([1,2,3,4], 5e-324)]:
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                analyze(values, rate)
    def test_extra_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'signal.csv'; db=Path(tmp)/'db'
            p.write_text('value\n1,2\n2\n3\n4\n')
            with self.assertRaises(ValueError):
                ingest(db,p,'A','H',1024,'mm/s','2026-11-27T12:00:00Z',True)
            self.assertFalse(db.exists())
    def test_existing_database_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'signal.csv'; db=Path(tmp)/'db'
            args=(db,p,'A','H',1024,'mm/s','2026-11-27T12:00:00Z',True)
            p.write_text('value\n1\n2\n3\n4\n'); ingest(*args)
            before=db.read_bytes()
            p.write_text('value\n1e308\n-1e308\n1e308\n-1e308\n')
            with self.assertRaises(ValueError): ingest(*args)
            self.assertEqual(before,db.read_bytes())
