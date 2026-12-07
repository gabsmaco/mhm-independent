import unittest, tempfile, json
from pathlib import Path
from app import export_route_review, review_rows
from route_store import import_route
from mhm import ingest

class GuiRouteReviewTests(unittest.TestCase):
    def test_export_and_rows(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); db=p/'db.sqlite'; route=p/'route.csv'; wave=p/'wave.csv'; out=p/'review.json'
            route.write_text('sequence,asset,point,unit,sample_rate_hz,samples\n1,A,H,mm/s,4,4\n2,A,V,mm/s,4,4\n')
            wave.write_text('value\n1\n2\n3\n4\n')
            key=import_route(db,route,'Demo')
            ingest(db,wave,'A','H',4,'mm/s','2026-11-26T00:00:00Z',True)
            result=export_route_review(db,key,True,out)
            self.assertEqual(json.loads(out.read_text()),result)
            self.assertEqual(review_rows(result),[(1,'A','H','mm/s',1,0,0),(2,'A','V','mm/s',0,0,0)])
            with self.assertRaises(FileExistsError): export_route_review(db,key,False,out)
            self.assertEqual(json.loads(out.read_text()),result)
            self.assertEqual(review_rows(export_route_review(db,key,False,p/'real.json'))[0][-3:],(0,0,0))
