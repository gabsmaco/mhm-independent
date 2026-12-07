import unittest,tempfile
from pathlib import Path
from scalar_history import ingest_scalars,FIELDS
from app_core import export_panel
from dashboard import render
from mhm import ingest
class ScalarDashboardTests(unittest.TestCase):
 def test_scalar_only(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'db'; p=Path(d)/'a.csv'; p.write_text(','.join(FIELDS)+'\nA,H,2026-11-25T12:00:00Z,mm/s,rms,2,true\nA,H,2026-11-26T12:00:00Z,mm/s,rms,3,true\nREAL,H,2026-11-26T12:00:00Z,mm/s,rms,9,false\n')
   ingest_scalars(db,p); before=db.read_bytes(); out=render(db); self.assertIn('Tendência escalar: rms',out); self.assertNotIn('REAL / H',out); self.assertNotIn('Espectro FFT',out); self.assertIn('REAL / H',render(db,False)); self.assertEqual(before,db.read_bytes()); export_panel(db,Path(d)/'out.html',True)
 def test_mixed_groups(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'db'; p=Path(d)/'a.csv'; p.write_text(','.join(FIELDS)+'\n<script>,H,2026-11-25T12:00:00Z,mm/s,rms,2,true\n<script>,H,2026-11-25T12:00:00Z,mm/s,peak,3,true\n<script>,H,2026-11-25T12:00:00Z,g,rms,4,true\n'); ingest_scalars(db,p)
   w=Path(d)/'w.csv'; w.write_text('value\n0\n1\n0\n-1\n'); ingest(db,w,'A','H',4,'mm/s','2026-11-25T12:00:00Z',True); out=render(db); self.assertEqual(out.count('(escalar importado)</option>'),3); self.assertIn('&lt;script&gt;',out); self.assertIn('Espectro FFT',out)
