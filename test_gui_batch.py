import unittest, tempfile, json, csv
from pathlib import Path
from app import import_batch
from batch_import import FIELDS
class GuiBatch(unittest.TestCase):
    def test_partial_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); db=p/'db.sqlite'; out=p/'report.json'; man=p/'manifest.csv'
            (p/'wave.csv').write_text('value\n0\n1\n0\n-1\n')
            with man.open('w',newline='') as f:
                w=csv.writer(f); w.writerow(FIELDS)
                for name in ['wave.csv','missing.csv']:
                    w.writerow([name,'A','H','4','mm/s','2026-11-25T12:00:00-03:00','true'])
            self.assertEqual(import_batch(db,man,out),(1,1))
            self.assertEqual([r['status'] for r in json.loads(out.read_text())],['ok','error'])
    def test_existing_report_prevents_import(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); out=p/'report.json'; out.write_text('original'); db=p/'db.sqlite'
            with self.assertRaises(FileExistsError): import_batch(db,p/'manifest.csv',out)
            self.assertFalse(db.exists()); self.assertEqual(out.read_text(),'original')
