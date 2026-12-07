import struct, tempfile, unittest, tkinter as tk
from pathlib import Path
from wfv_metadata_lab import inspect_metadata
from wfv_preview import Preview

class MetadataTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); p=Path(d.name)
        self.w=p/'abcdefgh.WFV'; self.w.write_bytes(struct.pack('<8h',*range(8)))
        self.t=self.w.with_suffix('.TTT'); self.t.write_bytes(struct.pack('<If4I',0x4c0583b0,5120,0,17,6,19))
        self.r=p/'test.rbm'; self.b=bytearray(512); self.b[156:168]=self.w.name.encode(); self.b[52:56]=self.b[116:120]=b'abcd'; struct.pack_into('<I',self.b,172,3); struct.pack_into('<I',self.b,180,4); self.r.write_bytes(self.b)
    def test_candidate(self):
        d=inspect_metadata(self.w,self.r,self.t); self.assertEqual(d['reference'],'candidate'); self.assertTrue(d['repeated_field_52_116']); self.assertTrue(d['field172_nonzero']); self.assertTrue(d['field180_nonzero']); self.assertTrue(d['ttt_layout_consistent'])
    def test_never_calibrates(self):
        d=inspect_metadata(self.w,self.r,self.t); self.assertFalse(d['eligible_for_measurement_import']); self.assertTrue(all(d[k] is None for k in ['sample_rate_hz','physical_scale','physical_unit','channel_layout']))
    def test_no_names(self): self.assertNotIn(self.w.name,str(inspect_metadata(self.w,self.r)))
    def test_empty(self): self.r.write_bytes(b''); self.assertEqual(inspect_metadata(self.w,self.r)['reference'],'absent')
    def test_ambiguous(self): self.r.write_bytes(self.b*2); self.assertEqual(inspect_metadata(self.w,self.r)['reference'],'ambiguous')
    def test_shift(self): self.r.write_bytes(b'x'+self.b); self.assertEqual(inspect_metadata(self.w,self.r)['reference'],'unexpected_layout')
    def test_short(self): self.r.write_bytes(self.b[:200]); self.assertEqual(inspect_metadata(self.w,self.r)['reference'],'unexpected_layout')
    def test_terminator(self): self.b[168]=1; self.r.write_bytes(self.b); self.assertEqual(inspect_metadata(self.w,self.r)['reference'],'unexpected_layout')
    def test_inconsistent_ttt(self): self.t.write_bytes(struct.pack('<If4I',0x4c0583b0,5120,0,17,9,19)); self.assertFalse(inspect_metadata(self.w,self.r,self.t)['ttt_layout_consistent'])
    def test_no_ttt(self): self.assertIsNone(inspect_metadata(self.w,self.r)['ttt_layout_consistent'])
    def test_input_unchanged(self):
        before=[p.read_bytes() for p in (self.w,self.r,self.t)]; inspect_metadata(self.w,self.r,self.t); self.assertEqual(before,[p.read_bytes() for p in (self.w,self.r,self.t)])
    def test_gui_invalidation(self):
        root=tk.Tk(); self.addCleanup(root.destroy); u=Preview(root); u.path.set(str(self.w)); u.rbm.set(str(self.r)); u.ttt.set(str(self.t)); u.check_metadata(); self.assertIn('candidato',u.metadata.get()); u.rbm.set(''); self.assertIn('sem verificação',u.metadata.get()); u.check_metadata(); self.assertIn('Falha',u.metadata.get()); u.rbm.set(str(self.r)); u.check_metadata(); u.endian.set('little'); self.assertIn('sem verificação',u.metadata.get())
