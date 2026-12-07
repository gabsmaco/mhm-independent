import math, unittest
from statistics_lab import (standard_stats, observed_rms, observed_stddev,
                            observed_moments, observed_waveform, observed_remove_dc, observed_rss)
from mhm import analyze

class StatisticsLab(unittest.TestCase):
    def test_standard(self):
        r=standard_stats([-2,2,-2,2]); self.assertEqual(r['rms'],2); self.assertEqual(r['crest'],1)
        self.assertEqual(r['excess_kurtosis'],-2); self.assertAlmostEqual(r['std_sample'],math.sqrt(16/3))
    def test_rms_prefix(self):
        self.assertAlmostEqual(observed_rms([3,4,100,200],2,2),math.sqrt(12.5))
    def test_rms_centered(self):
        self.assertEqual(observed_rms([10,14],remove_dc=True),2)
    def test_std_modes(self):
        x=[1,3,100,110]; self.assertAlmostEqual(observed_stddev(x,2,2),math.sqrt(50))
        for mode in ('float32','int32'): self.assertAlmostEqual(observed_stddev(x,2,2,mode),math.sqrt(2))
    def test_mixed_moments(self):
        skew,kurt=observed_moments([-1,1,-1,1]); self.assertEqual(skew,0); self.assertAlmostEqual(kurt,-2.4375)
    def test_constant(self):
        self.assertTrue(all(math.isnan(v) for v in observed_moments([2]*4)))
        self.assertIsNone(standard_stats([0]*4)['crest'])
    def test_waveform(self):
        a=observed_waveform([3,5],False); self.assertEqual(a['peak'],1); self.assertEqual(a['peak_to_peak'],2)
        self.assertAlmostEqual(a['rms'],math.sqrt(17),places=6); self.assertNotAlmostEqual(a['rms'],1)
    def test_remove_dc(self):
        x=[100,2,4,90]; self.assertEqual(observed_remove_dc(x,1,2),[100,-1,1,90]); self.assertEqual(x,[100,2,4,90])
    def test_rss(self):
        self.assertEqual(observed_rss([0,3,4,8],0,1,1,2),(5,1,2))
    def test_range_clamp(self):
        self.assertEqual(observed_rms([1,2,8],2,10),1)
        with self.assertRaises(ValueError): observed_rms([1],1,1)
    def test_safety(self):
        for x in ([],[float('nan')],[float('inf')]):
            with self.assertRaises(ValueError): standard_stats(x)
        with self.assertRaises(ValueError): observed_rss([1,2],0,0,0,1)
        with self.assertRaises(ValueError): observed_stddev([.1],mode='int32')
    def test_main_engine_unchanged(self):
        x=[3,5,3,5]; r=standard_stats(x); metrics,_,_=analyze(x,100)
        for k in ('rms','rms_ac','peak_to_peak'): self.assertAlmostEqual(metrics[k],r[k])
