import unittest,tempfile
from pathlib import Path
from mhm import ingest
from history import history,tree,trend,utc_timestamp
class HistoryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.db=Path(self.tmp.name)/'db'; self.p=Path(self.tmp.name)/'x.csv'; self.p.write_text('value\n1\n2\n3\n4\n')
  for t,u,s in [('2026-11-25T10:00:00-03:00','mm/s',True),('2026-11-25T12:00:00Z','mm/s',True),('2026-11-25T12:00:00Z','g',True),('2026-11-25T12:00:00Z','mm/s',False)]: ingest(self.db,self.p,'Motor','H',8,u,t,s)
 def test_separation(self):
  self.assertEqual(len(history(self.db)),1); self.assertEqual(len(history(self.db,synthetic=True)),3)
 def test_order(self):
  r=history(self.db,unit='mm/s',synthetic=True); self.assertEqual([x['timestamp'][11:13] for x in r],['12','13'])
 def test_tree(self): self.assertEqual(tree(history(self.db,synthetic=True)),{'Motor':{'H':['g','mm/s']}})
 def test_alarm(self):
  r=history(self.db,synthetic=True); self.assertEqual([x['alarm'] for x in trend(r,'Motor','H','mm/s',2,3)],['ATENCAO']*2); self.assertEqual(trend(r,'Motor','H','mm/s')[0]['alarm'],'NAO_CONFIGURADO')
 def test_invalid(self):
  with self.assertRaises(ValueError): utc_timestamp('2026-11-25T12:00:00')
  with self.assertRaises(ValueError): trend([], 'Motor','H','g',3,2)
  with self.assertRaises(ValueError): trend(history(self.db)+history(self.db,synthetic=True),'Motor','H','mm/s')
if __name__=='__main__': unittest.main()
