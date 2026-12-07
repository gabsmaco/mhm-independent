import unittest,tempfile
from pathlib import Path
from scalar_history import ingest_scalars,read_scalars,FIELDS
class ScalarTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.db=Path(self.tmp.name)/'db'; self.csv=Path(self.tmp.name)/'a.csv'
    def write(self, rows): self.csv.write_text(','.join(FIELDS)+'\n'+'\n'.join(rows)+'\n')
    def test_roundtrip(self):
        self.write(['A,H,2026-11-25T12:00:00-03:00,mm/s,rms,2,true']); self.assertEqual(ingest_scalars(self.db,self.csv)['inserted'],1); self.assertEqual(ingest_scalars(self.db,self.csv)['inserted'],0); r=read_scalars(self.db,True)[0]; self.assertEqual(r['value'],2); self.assertIn('15:00:00',r['timestamp']); self.assertEqual(read_scalars(self.db,False),[])
    def test_atomic_validation(self):
        self.write(['A,H,2026-11-25T12:00:00Z,mm/s,rms,2,true','A,H,2026-11-25T12:00:00Z,mm/s,rms,nan,true']); self.assertRaises(ValueError,ingest_scalars,self.db,self.csv); self.assertFalse(self.db.exists())
    def test_filter(self):
        self.write(['A,H,2026-11-25T12:00:00Z,mm/s,rms,2,true','A,H,2026-11-25T12:00:00Z,mm/s,peak,3,true']); ingest_scalars(self.db,self.csv); self.assertEqual(len(read_scalars(self.db,True,metric='peak')),1)
    def test_timezone_required(self):
        self.write(['A,H,2026-11-25T12:00:00,mm/s,rms,2,true']); self.assertRaises(ValueError,ingest_scalars,self.db,self.csv)
