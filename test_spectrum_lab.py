import unittest, math
import numpy as np
from spectrum_lab import spectrum, window, observed_geometry, observed_spectrum_candidate

class SpectrumLabTests(unittest.TestCase):
    def test_hann_symmetry(self):
        np.testing.assert_allclose(window(5), [0,.5,1,.5,0], atol=1e-15)
    def test_hamming(self):
        np.testing.assert_allclose(window(5,'hamming'), [.08,.54,1,.54,.08],atol=1e-15)
    def test_flattop(self):
        w=window(129,'flattop'); np.testing.assert_allclose(w,w[::-1],atol=1e-14)
        self.assertAlmostEqual(w[64],1,places=7)
    def test_bin_tone_peak(self):
        n=1024; x=3*np.sin(2*np.pi*32*np.arange(n)/n)
        for kind in ('rectangular','hann','hamming','flattop'):
            f,a,p=spectrum(x,n,kind); self.assertEqual(f[np.argmax(a)],32); self.assertAlmostEqual(a[32],3,places=4)
    def test_parseval_rectangular_even_odd(self):
        for n in (64,65):
            x=np.arange(n,dtype=float); f,a,p=spectrum(x,128,'rectangular',False)
            self.assertAlmostEqual(p.sum()*128/n,np.mean(x*x),places=9)
    def test_psd_windowed_energy(self):
        x=np.arange(65,dtype=float); w=window(65); f,a,p=spectrum(x,100,remove_dc=False)
        self.assertAlmostEqual(p.sum()*100/65,np.sum((x*w)**2)/np.sum(w*w),places=9)
    def test_dc_and_nyquist(self):
        _,a,_=spectrum(np.ones(16)*2,16,'rectangular',False); self.assertAlmostEqual(a[0],2)
        _,a,_=spectrum((-1.)**np.arange(16)*3,16,'rectangular'); self.assertAlmostEqual(a[-1],3)
    def test_constant_dc_removal(self):
        _,a,p=spectrum(np.full(33,.1),100); self.assertFalse(np.any(a)); self.assertFalse(np.any(p))
    def test_observed_geometry(self):
        self.assertEqual(observed_geometry(1024,2560),(400,1000,2.5))
        with self.assertRaises(ValueError): observed_geometry(1000,2560)
    def test_observed_candidate_direct_dft(self):
        x=np.array([1,2,-1,3,5,1,-2,0],dtype=float)
        for hann in (False,True):
            f,a,span=observed_spectrum_candidate(x,80,hann)
            y=x*window(8) if hann else x
            expected=[abs(sum(v*complex(math.cos(2*math.pi*k*j/8),math.sin(2*math.pi*k*j/8)) for j,v in enumerate(y)))*math.sqrt(2)/8*(2 if hann else 1) for k in range(3)]
            np.testing.assert_allclose(a,expected,rtol=1e-6,atol=1e-7)
    def test_invalid(self):
        for x,fs in (([1,2,3],10),([1,2,3,float('nan')],10),([1,2,3,4],0)):
            with self.assertRaises(ValueError): spectrum(x,fs)
        with self.assertRaises(ValueError): window(8,'unknown')
