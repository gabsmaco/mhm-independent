import unittest
import tempfile
import struct
from pathlib import Path
import numpy as np
from legacy_waveform_lab import counts, wfv_profile, ttt_profile, rbm_header_profile, read_bounded, MAX_BYTES


def ttt(indices=(0, 10, 20), scalar=5120., marker=0x4c0583b0):
    return struct.pack('<If', marker, scalar) + b''.join(struct.pack('<II', x, 999) for x in indices)


class LegacyWaveformTests(unittest.TestCase):
    def test_little(self):
        self.assertEqual(wfv_profile(np.arange(1000,dtype='<i2').tobytes())['byte_order_candidate'],'little')
    def test_big(self):
        self.assertEqual(wfv_profile(np.arange(1000,dtype='>i2').tobytes())['byte_order_candidate'],'big')
    def test_zero(self):
        self.assertEqual(wfv_profile(bytes(100))['byte_order_candidate'],'inconclusive')
    def test_mixed(self):
        b=np.arange(4096,dtype='<i2').tobytes()+np.arange(4096,dtype='>i2').tobytes()
        self.assertEqual(wfv_profile(b)['byte_order_candidate'],'inconclusive')
    def test_words(self):
        np.testing.assert_array_equal(counts(struct.pack('>hh',-32768,32767),'big'),[-32768,32767])
    def test_bad_wfv(self):
        for b in (b'',b'abc',b'aa'):
            with self.assertRaises(ValueError): wfv_profile(b)
    def test_short_final(self):
        b=np.arange(4096,dtype='<i2').tobytes()+b'\0\0'
        self.assertEqual(wfv_profile(b)['window_votes']['inconclusive'],1)
    def test_invalid_window(self):
        with self.assertRaises(ValueError): wfv_profile(bytes(8),3)
    def test_valid_ttt(self):
        r=ttt_profile(ttt(),21)
        self.assertTrue(r['layout_consistent']); self.assertEqual(r['pair_count'],3)
    def test_out_of_range(self):
        self.assertFalse(ttt_profile(ttt(),20)['layout_consistent'])
    def test_nonmonotone(self):
        for indices in ((0,10,10),(0,20,10),(1,10,20)):
            self.assertFalse(ttt_profile(ttt(indices),30)['layout_consistent'])
    def test_invalid_scalar(self):
        for scalar in (0.,-1.,float('nan'),float('inf')):
            self.assertFalse(ttt_profile(ttt(scalar=scalar),30)['layout_consistent'])
    def test_marker(self):
        self.assertFalse(ttt_profile(ttt(marker=1),30)['layout_consistent'])
    def test_bad_ttt(self):
        for b in (b'',ttt()[:-1]):
            with self.assertRaises(ValueError): ttt_profile(b,30)
    def test_rbm(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'candidate.rbm'; p.write_bytes(bytes(28)+b'MT4.00'+bytes(478))
            r=rbm_header_profile(p); self.assertTrue(r['mt400_at_offset28']); self.assertTrue(r['aligned_512'])
            p.write_bytes(b'abc'); r=rbm_header_profile(p); self.assertFalse(r['complete_header_candidate']); self.assertFalse(r['aligned_512'])
    def test_bounded(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'large';
            with p.open('wb') as f: f.truncate(MAX_BYTES+1)
            with self.assertRaises(ValueError): read_bounded(p)
    def test_no_raw_values(self):
        r=ttt_profile(ttt(),30)
        self.assertNotIn('indices',r); self.assertNotIn('scalar',r)

if __name__ == '__main__': unittest.main()
