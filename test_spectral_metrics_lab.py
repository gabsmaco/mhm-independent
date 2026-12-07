import unittest, math
import numpy as np
from spectral_metrics_lab import window_metrics, band_rms
from spectrum_lab import spectrum

class SpectralMetricsTests(unittest.TestCase):
    def test_rectangular(self):
        self.assertEqual(window_metrics(64,128,'rectangular'),dict(coherent_gain=1,enbw_bins=1,enbw_hz=2))
    def test_hann_closed_form(self):
        for n in (8,65,1024):
            m=window_metrics(n,1000)
            self.assertAlmostEqual(m['coherent_gain'],(n-1)/(2*n))
            self.assertAlmostEqual(m['enbw_bins'],1.5*n/(n-1))
    def test_two_tones(self):
        n=128; t=np.arange(n); x=3*np.sin(2*np.pi*8*t/n)+4*np.cos(2*np.pi*24*t/n)
        _,_,p=spectrum(x,n,'rectangular',False)
        self.assertAlmostEqual(band_rms(p,n,n,7,9),3/math.sqrt(2))
        self.assertAlmostEqual(band_rms(p,n,n,23,25),4/math.sqrt(2))
        self.assertAlmostEqual(band_rms(p,n,n,0,64),5/math.sqrt(2))
    def test_odd_parseval(self):
        x=np.arange(65.); _,_,p=spectrum(x,100,'rectangular',False)
        self.assertAlmostEqual(band_rms(p,100,65,0,50),math.sqrt(np.mean(x*x)))
    def test_dc_nyquist(self):
        x=2+3*(-1.)**np.arange(64); _,_,p=spectrum(x,64,'rectangular',False)
        self.assertAlmostEqual(band_rms(p,64,64,0,0),2)
        self.assertAlmostEqual(band_rms(p,64,64,32,32),3)
    def test_invalid(self):
        for p,lo,hi in (([1],0,2),([1,-1,1],0,2),([1,1,float('nan')],0,2),([1,1,1],2,1)):
            with self.assertRaises(ValueError): band_rms(p,4,4,lo,hi)
        with self.assertRaises(ValueError): window_metrics(64,0)
