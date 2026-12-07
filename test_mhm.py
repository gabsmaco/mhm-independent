from contextlib import closing
import unittest,tempfile,sqlite3
from pathlib import Path
import numpy as np
from mhm import analyze,ingest
class Tests(unittest.TestCase):
 def test_sine(self):
  x=2*np.sin(2*np.pi*50*np.arange(1024)/1024); m,_,_=analyze(x,1024); self.assertAlmostEqual(m['rms'],2**.5); self.assertAlmostEqual(m['dominant_hz'],50); self.assertAlmostEqual(m['dominant_peak'],2)
 def test_dc(self):
  m,_,_=analyze(np.ones(8)*3,8); self.assertEqual(m['rms'],3); self.assertEqual(m['rms_ac'],0); self.assertIsNone(m['dominant_hz'])
 def test_nyquist(self):
  m,_,_=analyze((-1.)**np.arange(8),8); self.assertAlmostEqual(m['dominant_peak'],1)
 def test_invalid(self):
  for x,fs in [([1,2],1),([1,2,3,float('nan')],1),([1,2,3,4],0)]:
   with self.assertRaises(ValueError): analyze(x,fs)
 def test_ingest(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'x.csv'; p.write_text('value\n1\n2\n3\n4\n'); db=Path(d)/'x.db'; args=(db,p,'motor','H',8,'mm/s','2026-11-25T12:00:00-03:00',True); self.assertEqual(ingest(*args)[0],ingest(*args)[0]);
   with closing(sqlite3.connect(db)) as c, c: self.assertEqual(c.execute('select count(*),synthetic from measurements').fetchone(),(1,1))
if __name__=='__main__': unittest.main()
