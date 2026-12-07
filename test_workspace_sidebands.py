import tempfile, unittest, tkinter as tk
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from mhm import ingest
from workspace import Workspace

class WorkspaceSidebandsTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); p=Path(tmp.name); db=p/'db.sqlite'; src=p/'s.csv'
        t=np.arange(1024)/1024; np.savetxt(src,np.cos(2*np.pi*100*t),header='value',comments=''); ingest(db,src,'Demo','H',1024,'g','2026-11-27T00:00:00Z',True)
        self.db=db; self.before=db.read_bytes(); self.root=tk.Tk(); self.addCleanup(self.root.destroy); self.ui=Workspace(self.root,db); self.ui.tabs.select(1); self.root.update(); self.key='Espectro FFT'; self.c=self.ui.canvases[self.key][-1]
    def apply(self):
        for k,v in {'Portadora Hz':'100','Espaçamento Hz':'10','Bandas por lado':'2','Harmônicos':'3'}.items(): self.ui.side_params[k].set(v)
        self.ui.apply_sidebands()
    def test_overlay_and_readonly(self):
        self.apply(); self.assertEqual(len(self.c.find_withtag('cursor_overlay')),7); self.assertEqual(self.before,self.db.read_bytes())
    def test_clip_zoom(self):
        self.apply(); self.ui.views[self.key]=(90,110); self.ui.draw(self.key); self.assertEqual(len(self.c.find_withtag('cursor_overlay')),3); self.ui.reset_zoom(); self.assertEqual(len(self.c.find_withtag('cursor_overlay')),7)
    def test_invalidate(self):
        self.apply(); self.ui.side_params['Espaçamento Hz'].set('0'); self.assertFalse(self.c.find_withtag('cursor_overlay')); self.ui.apply_sidebands(); self.assertIn('inválidos',self.ui.side_status.get())
    def test_cursor_copy(self):
        self.ui.cursors[self.key]=100; self.ui.last_spectral_cursor=self.key; self.ui.use_carrier_cursor(); self.assertEqual(float(self.ui.side_params['Portadora Hz'].get()),100.)
    def test_dc_rejected(self):
        self.ui.cursors[self.key]=0; self.ui.last_spectral_cursor=self.key; self.ui.use_carrier_cursor(); self.assertIn('não DC',self.ui.side_status.get())
    def test_selection_reset(self):
        self.apply(); self.ui.select(); self.assertFalse(self.ui.cursor_overlays); self.assertIsNone(self.ui.last_spectral_cursor)
    def test_panel(self):
        self.ui.toggle_sidebands(); self.root.update(); self.assertTrue(self.ui.side_panel.winfo_ismapped()); self.ui.toggle_sidebands(); self.root.update(); self.assertFalse(self.ui.side_panel.winfo_ismapped())
    def test_coexist_with_bearing_markers(self):
        self.ui.marker_params['RPM'].set('1800'); self.ui.apply_markers(); self.apply()
        self.assertEqual(len(self.c.find_withtag('fault_marker')),3)
        self.assertEqual(len(self.c.find_withtag('cursor_overlay')),7)
    def test_real_cursor_handler(self):
        l,r=86,self.c.winfo_width()-18
        self.ui.read_cursor(self.key,SimpleNamespace(widget=self.c,x=l+(r-l)*100/512,y=55))
        self.ui.use_carrier_cursor(); self.assertEqual(float(self.ui.side_params['Portadora Hz'].get()),100.)
    def test_lab_invalidation(self):
        self.apply(); self.ui.clear_lab(); self.assertFalse(self.ui.cursor_overlays)
