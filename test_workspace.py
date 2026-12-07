import tempfile, unittest, tkinter as tk
from pathlib import Path
from mhm import ingest
from workspace import Workspace, read_measurement

class WorkspaceTests(unittest.TestCase):
    def test_readonly_and_origin(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); db=p/'d.sqlite'; csv=p/'s.csv'; csv.write_text('value\n0\n1\n0\n-1\n'); i,*_=ingest(db,csv,'Motor','H',4,'mm/s','2026-11-27T00:00:00Z',True)
            before=db.read_bytes(); self.assertEqual(read_measurement(db,i,True)[0],4)
            with self.assertRaises(ValueError): read_measurement(db,i,False)
            self.assertEqual(db.read_bytes(),before)
            root=tk.Tk()
            try:
                ui=Workspace(root,db); root.update(); self.assertEqual(ui.selected,i); self.assertEqual(set(ui.series),{'Espectro FFT','Forma de onda','Tendência'}); ui.kind.set('rectangular'); ui.select(); root.update(); self.assertAlmostEqual(ui.series['Espectro FFT'][1][1],1.)
                ui.synthetic.set(False); ui.reload(); root.update(); self.assertIsNone(ui.selected); self.assertEqual(ui.series,{})
            finally: root.destroy()
            self.assertEqual(db.read_bytes(),before)
    def test_missing_database_not_created(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'absent.sqlite'; root=tk.Tk()
            try: ui=Workspace(root,p); root.update(); self.assertFalse(p.exists()); self.assertEqual(ui.rows,[])
            finally: root.destroy()
