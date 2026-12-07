import unittest,tempfile
from pathlib import Path
from app import import_measurement,export_panel
class AppFlow(unittest.TestCase):
    def test_import_panel(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); db=p/'test.sqlite'; out=p/'panel.html'
            args=(db,Path(__file__).with_name('amostra_sintetica.csv'),'DEMO','H','1024','mm/s','2026-11-25T12:00:00-03:00',True)
            i,m,*_=import_measurement(*args); self.assertAlmostEqual(m['dominant_hz'],50); self.assertEqual(i,import_measurement(*args)[0]); export_panel(db,out,True)
            self.assertIn('DADOS SINTÉTICOS',out.read_text()); self.assertIn('DEMO / H',out.read_text())
            with self.assertRaises(FileExistsError): export_panel(db,out,True)
    def test_invalid_rate(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'test.sqlite'
            with self.assertRaises(ValueError): import_measurement(db,Path(__file__).with_name('amostra_sintetica.csv'),'A','H','0','mm/s','2026-11-25T12:00:00-03:00',True)
            self.assertFalse(db.exists())
