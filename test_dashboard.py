import unittest,tempfile,sqlite3
from pathlib import Path
from mhm import ingest
from dashboard import render
class DashboardTests(unittest.TestCase):
 def test_dashboard(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'test.db'; sample=Path(d)/'a.csv';sample.write_text('value\n0\n1\n0\n-1\n')
   ingest(db,sample,'<script>alert(1)</script>','H',4,'mm/s','2026-11-25T12:00:00Z',True)
   ingest(db,sample,'REAL','H',4,'mm/s','2026-11-25T12:00:00Z',False)
   before=db.read_bytes(); out=render(db)
   self.assertIn('DADOS SINTÉTICOS',out);self.assertIn('Forma de onda',out);self.assertIn('Tendência RMS',out);self.assertIn('&lt;script&gt;',out);self.assertNotIn('<script>alert(1)</script>',out);self.assertNotIn('REAL / H',out);self.assertEqual(before,db.read_bytes())
   self.assertIn('REAL / H',render(db,False))
 def test_empty(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'test.db'; sample=Path(d)/'a.csv';sample.write_text('value\n0\n1\n0\n-1\n');ingest(db,sample,'A','H',4,'mm/s','2026-11-25T12:00:00Z',True)
   self.assertIn('Nenhuma medição',render(db,False))
