import unittest,tempfile
from pathlib import Path
from route_store import import_route
from route_review import review
from mhm import ingest
from scalar_history import ingest_scalars

class ReviewTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.db=Path(t.name)/'db.sqlite'; self.src=Path(t.name)/'wave.csv'; self.src.write_text('value\n1\n2\n3\n4\n'); self.route=Path(t.name)/'route.csv'; self.route.write_text('sequence,asset,point,unit,sample_rate_hz,samples\n1,A,H,mm/s,4,4\n2,A,V,mm/s,4,4\n'); self.id=import_route(self.db,self.route,'Demo')
    def add(self,fs=4,synthetic=True,unit='mm/s'):
        return ingest(self.db,self.src,'A','H',fs,unit,'2026-11-26T00:00:00Z',synthetic)[0]
    def test_empty(self):
        self.assertEqual(review(self.db,self.id,True)['points'][0]['compatible_waveform_ids'],[])
    def test_match_and_mismatch(self):
        a=self.add(); b=self.add(8); self.add(unit='g'); p=review(self.db,self.id,True)['points'][0]; self.assertEqual(p['compatible_waveform_ids'],[a]); self.assertEqual(p['incompatible_waveform_ids'],[b])
    def test_origin(self):
        self.add(); self.assertEqual(review(self.db,self.id,False)['points'][0]['compatible_waveform_ids'],[])
    def test_scalar_separate(self):
        s=self.src.with_name('scalar.csv'); s.write_text('asset,point,timestamp,unit,metric,value,synthetic\nA,H,2026-11-26T00:00:00Z,mm/s,rms,2,true\n'); ingest_scalars(self.db,s); p=review(self.db,self.id,True)['points'][0]; self.assertEqual(p['scalar_records'],1); self.assertEqual(p['compatible_waveform_ids'],[])
    def test_missing_route(self):
        with self.assertRaises(ValueError): review(self.db,999,True)
