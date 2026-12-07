import struct, tempfile, unittest, tkinter as tk
from pathlib import Path
import numpy as np
from wfv_preview import load_preview, minmax_bins, Preview
from suite import Suite

class WfvPreviewTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.p=Path(d.name)/'demo.WFV'; self.t=self.p.with_suffix('.TTT')
        self.raw=struct.pack('<8h',0,1,-9,2,32767,-32768,3,4); self.p.write_bytes(self.raw)
        self.t.write_bytes(struct.pack('<If4I',0x4c0583b0,5120,0,17,6,19))
    def test_raw(self):
        d=load_preview(self.p,'little'); self.assertEqual(d['words'].tolist(),[0,1,-9,2,32767,-32768,3,4]); self.assertFalse(d['calibrated']); self.assertIsNone(d['sample_rate_hz']); self.assertIsNone(d['physical_unit']); self.assertEqual(self.p.read_bytes(),self.raw)
    def test_endian(self): self.assertEqual(load_preview(self.p,'big')['words'].tolist(),list(struct.unpack('>8h',self.raw)))
    def test_no_guess(self):
        with self.assertRaises(ValueError): load_preview(self.p,'')
    def test_aux(self):
        d=load_preview(self.p,'little',self.t); self.assertEqual(d['indices'].tolist(),[0,6]); self.assertEqual(d['header_scalar'],5120); self.assertIsNone(d['sample_rate_hz'])
    def test_aux_invalid(self):
        self.t.write_bytes(struct.pack('<If4I',0x4c0583b0,5120,0,17,8,19));
        with self.assertRaises(ValueError): load_preview(self.p,'little',self.t)
    def test_wrong_stem(self):
        with self.assertRaises(ValueError): load_preview(self.p,'little',self.t.with_name('other.TTT'))
    def test_bins_extrema(self):
        x=load_preview(self.p,'little')['words']; self.assertEqual(minmax_bins(x,0,8,2).tolist(),[[0,4,-9,2],[4,8,-32768,32767]])
    def test_bins_slice(self): self.assertEqual(minmax_bins(np.array([8,1,2,3,9]),1,4,2).tolist(),[[1,2,1,1],[2,4,2,3]])
    def test_bins_short(self): self.assertEqual(minmax_bins(np.arange(8),3,4,100).tolist(),[[3,4,3,3]])
    def test_bins_invalid(self):
        for a,b,c in [(-1,3,1),(0,9,1),(2,2,1),(0,2,0),(0,2,4097)]:
            with self.assertRaises(ValueError): minmax_bins(np.arange(8),a,b,c)
    def gui(self):
        root=tk.Tk(); self.addCleanup(root.destroy); ui=Preview(root); root.update(); ui.path.set(str(self.p)); ui.endian.set('little'); ui.ttt.set(str(self.t)); ui.load(); root.update(); return root,ui
    def test_gui_load_and_invalidate(self):
        root,u=self.gui(); self.assertIsNotNone(u.data); self.assertGreater(len(u.canvas.find_all()),0); u.endian.set('big'); self.assertIsNone(u.data); self.assertEqual(u.canvas.find_all(),())
    def test_gui_invalid_range(self):
        root,u=self.gui(); u.stop.set('99'); u.draw(); self.assertIn('inválido',u.status.get()); self.assertEqual(u.canvas.find_all(),()); u.reset(); self.assertGreater(len(u.canvas.find_all()),0)
    def test_suite_opens_without_database(self):
        root=tk.Tk(); self.addCleanup(root.destroy); db=self.p.with_suffix('.sqlite'); s=Suite(root,db); w=s.open_tool('wfv'); root.update(); self.assertTrue(any(isinstance(c,Preview) for c in w.winfo_children())); self.assertIs(s.open_tool('wfv'),w); self.assertFalse(db.exists())
