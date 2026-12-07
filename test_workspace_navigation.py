import tempfile, unittest, tkinter as tk
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from mhm import ingest
from workspace import Workspace

class WorkspaceNavigationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        p=Path(self.tmp.name); self.db=p/'demo.sqlite'; src=p/'signal.csv'; t=np.arange(4096)/4096
        np.savetxt(src,(2+.4*np.cos(2*np.pi*35*t))*np.cos(2*np.pi*600*t),header='value',comments='')
        ingest(self.db,src,'Demo','H',4096,'g','2026-11-27T00:00:00Z',True)
        self.before=self.db.read_bytes(); self.root=tk.Tk(); self.addCleanup(self.root.destroy); self.ui=Workspace(self.root,self.db); self.root.update()
        self.key='Espectro FFT'; self.ui.tabs.select(1); self.root.update(); self.c=self.ui.canvases[self.key][-1]
    def event(self,frac=.5,delta=120): return SimpleNamespace(widget=self.c,x=round(86+frac*(self.c.winfo_width()-104)),y=55,delta=delta)
    def markers(self):
        for k,v in {'RPM':'1800','Elementos':'8','d':'10','D':'50','Harmônicos':'2'}.items(): self.ui.marker_params[k].set(v)
        self.ui.apply_markers()
    def test_zoom_and_reset(self):
        self.ui.wheel_zoom(self.key,self.event()); self.assertEqual(self.ui.bounds(self.key)[1]-self.ui.bounds(self.key)[0],1024); self.ui.reset_zoom(self.key); self.assertEqual(self.ui.bounds(self.key),(0,2048))
    def test_zoom_cursor(self):
        self.ui.wheel_zoom(self.key,self.event()); self.ui.read_cursor(self.key,self.event(0)); self.assertEqual(self.ui.cursors[self.key],self.ui.bounds(self.key)[0]); self.assertTrue(self.c.find_withtag('cursor'))
    def test_markers_and_readonly(self):
        self.markers(); self.assertEqual(len(self.ui.markers),10); self.assertEqual(len(self.c.find_withtag('fault_marker')),10); self.assertEqual(self.before,self.db.read_bytes())
    def test_zoom_clips(self):
        self.markers(); self.ui.wheel_zoom(self.key,self.event(1)); self.assertFalse(self.c.find_withtag('fault_marker')); self.ui.reset_zoom(); self.assertEqual(len(self.c.find_withtag('fault_marker')),10)
    def test_parameter_invalidation(self):
        self.markers(); self.ui.marker_params['RPM'].set('0'); self.assertFalse(self.c.find_withtag('fault_marker')); self.ui.apply_markers(); self.assertIn('inválidos',self.ui.marker_status.get())
    def test_selection_resets(self):
        self.markers(); self.ui.wheel_zoom(self.key,self.event()); self.ui.select(); self.assertEqual(self.ui.views,{}); self.assertEqual(self.ui.markers,[])
    def test_envelope_and_impact_overlay(self):
        self.markers(); self.ui.lab_params['Faixa baixa (Hz)'].set('400'); self.ui.lab_params['Faixa alta (Hz)'].set('800'); self.ui.run_lab(); self.ui.tabs.select(self.ui.lab_page); self.root.update()
        c=self.ui.canvases['Espectro de impactos'][0]; self.assertEqual(len(c.find_withtag('fault_marker')),sum(f<=256 for _,f,_ in self.ui.markers)); self.assertEqual(self.before,self.db.read_bytes())
