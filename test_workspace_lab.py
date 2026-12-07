import tempfile, unittest, tkinter as tk
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from mhm import ingest
from workspace import Workspace

class WorkspaceLabTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        p=Path(self.tmp.name); self.db=p/'demo.sqlite'; csv=p/'signal.csv'
        t=np.arange(4096)/4096
        np.savetxt(csv,(2+.4*np.cos(2*np.pi*35*t))*np.cos(2*np.pi*600*t),header='value',comments='')
        ingest(self.db,csv,'Demo','H',4096,'g','2026-11-27T00:00:00Z',True)
        self.before=self.db.read_bytes(); self.root=tk.Tk(); self.addCleanup(self.root.destroy)
        self.ui=Workspace(self.root,self.db); self.root.update()
        self.ui.kind.set('rectangular'); self.ui.select()
        for key,val in [('Faixa baixa (Hz)','400'),('Faixa alta (Hz)','800'),('FIR (coef.)','201'),('Bloco (amostras)','8')]: self.ui.lab_params[key].set(val)
    def test_calculate_and_readonly(self):
        self.ui.run_lab(); f,a,*_=self.ui.series['Espectro de envelope']; self.assertEqual(f[np.argmax(a)],35); self.assertAlmostEqual(a[35],.4,delta=.02); self.assertEqual(self.db.read_bytes(),self.before)
    def test_impact_grid(self):
        self.ui.run_lab(); self.assertEqual(self.ui.series['Espectro de impactos'][0][-1],256); self.assertIn('descartadas 0',self.ui.lab_status.get())
    def test_parameter_change_clears(self):
        self.ui.run_lab(); self.ui.lab_params['Faixa alta (Hz)'].set('900'); self.assertNotIn('Envelope',self.ui.series); self.assertIn('Espectro FFT',self.ui.series)
    def test_invalid_band(self):
        self.ui.run_lab(); self.ui.lab_params['Faixa alta (Hz)'].set('2048'); self.ui.run_lab(); self.assertNotIn('Envelope',self.ui.series); self.assertIn('recusada',self.ui.lab_status.get())
    def test_origin_switch_clears(self):
        self.ui.run_lab(); self.ui.synthetic.set(False); self.ui.reload(); self.ui.run_lab(); self.assertEqual(self.ui.series,{}); self.assertIn('Selecione',self.ui.lab_status.get())
    def test_cursor(self):
        self.ui.run_lab(); self.ui.tabs.select(self.ui.lab_page); self.root.update(); c=self.ui.canvases['Espectro de envelope'][0]; self.ui.read_cursor('Espectro de envelope',SimpleNamespace(widget=c,x=86,y=42)); self.assertIn('0 Hz',self.ui.cursor_status.get()); self.assertTrue(c.find_withtag('cursor'))
    def test_window_change_clears(self):
        self.ui.run_lab(); self.ui.kind.set('hann'); self.ui.select(); self.assertNotIn('Envelope',self.ui.series)
    def test_short_blocks(self):
        self.ui.lab_params['Bloco (amostras)'].set('2048'); self.ui.run_lab(); self.assertNotIn('Envelope',self.ui.series)
