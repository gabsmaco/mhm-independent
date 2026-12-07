import unittest, math
import numpy as np
from band_analysis import band_energy, observed_band_rss

class BandTests(unittest.TestCase):
    def setUp(self):
        t=np.arange(1024)/1024
        self.x=3*np.sin(2*np.pi*32*t)+2*np.cos(2*np.pi*96*t)
    def test_tone_band(self):
        r=band_energy(self.x,1024,31,33,'rectangular')
        self.assertAlmostEqual(r['rms'],3/math.sqrt(2),places=10)
        self.assertEqual(r['peak_hz'],32)
        self.assertEqual(r['bins'],3)
    def test_two_tones(self):
        r=band_energy(self.x,1024,0,512,'rectangular')
        self.assertAlmostEqual(r['energy'],6.5,places=10)
    def test_hann_energy(self):
        r=band_energy(self.x,1024,29,35,'hann')
        self.assertAlmostEqual(r['rms'],3/math.sqrt(2),places=5)
    def test_empty_band(self):
        self.assertIsNone(band_energy(self.x,1024,32.1,32.2)['peak_hz'])
    def test_dc(self):
        self.assertAlmostEqual(band_energy([2]*16,16,0,0,'rectangular',False)['rms'],2)
    def test_nyquist(self):
        self.assertAlmostEqual(band_energy((-1.)**np.arange(16)*3,16,8,8,'rectangular')['rms'],3)
    def test_invalid(self):
        for lo,hi in ((-1,2),(3,1),(0,513),(float('nan'),10)):
            with self.assertRaises(ValueError): band_energy(self.x,1024,lo,hi)
    def test_observed_rss(self):
        self.assertEqual(observed_band_rss([100,3,4,100],1,2),5)
    def test_observed_correction(self):
        self.assertAlmostEqual(observed_band_rss([3,4],0,1,1),5*0.8164966702461243,places=6)
    def test_observed_reject(self):
        for a,b,c,d in (([1],0,1,0),([1],0,0,2),([-1],0,0,0),([float('nan')],0,0,0)):
            with self.assertRaises(ValueError): observed_band_rss(a,b,c,d)
