import unittest
import numpy as np
from waveform_filter_lab import design_fir, apply_fir, convert_waveform

class FilterTests(unittest.TestCase):
    def setUp(self):
        self.fs=1024.; self.t=np.arange(1024)/self.fs
        self.a=np.sin(2*np.pi*20*self.t); self.b=np.cos(2*np.pi*180*self.t); self.c=np.sin(2*np.pi*400*self.t)
    def test_lowpass_dc(self):
        h=design_fir(self.fs,'lowpass',90,101); self.assertAlmostEqual(h.sum(),1); np.testing.assert_allclose(h,h[::-1])
    def test_highpass_dc(self): self.assertAlmostEqual(design_fir(self.fs,'highpass',90).sum(),0,places=12)
    def test_bandpass_dc(self): self.assertAlmostEqual(design_fir(self.fs,'bandpass',[100,260]).sum(),0,places=12)
    def test_lowpass_signal(self):
        y=apply_fir(self.a+self.b+self.c,design_fir(self.fs,'lowpass',90),boundary='wrap'); np.testing.assert_allclose(y,self.a,atol=.012)
    def test_highpass_signal(self):
        y=apply_fir(self.a+self.b+self.c,design_fir(self.fs,'highpass',90),boundary='wrap'); np.testing.assert_allclose(y,self.b+self.c,atol=.012)
    def test_bandpass_signal(self):
        y=apply_fir(self.a+self.b+self.c,design_fir(self.fs,'bandpass',[100,260]),boundary='wrap'); np.testing.assert_allclose(y,self.b,atol=.012)
    def test_reflect_constant(self): np.testing.assert_allclose(apply_fir(np.ones(1024),design_fir(self.fs,'lowpass',90)),1)
    def test_impulse(self):
        h=design_fir(self.fs,'lowpass',90,31); x=np.zeros(101); x[50]=1; y=apply_fir(x,h); np.testing.assert_allclose(y[35:66],h); self.assertAlmostEqual(y.sum(),1)
    def test_edges_distinct(self):
        x=np.ones(200); h=design_fir(self.fs,'lowpass',90); self.assertNotAlmostEqual(apply_fir(x,h,boundary='constant')[0],1)
    def test_invalid_cutoffs(self):
        for kind,cut in [('lowpass',0),('highpass',512),('bandpass',[200,100]),('bandpass',[100]),('lowpass',[50])]:
            with self.subTest(kind=kind,cut=cut),self.assertRaises(ValueError): design_fir(self.fs,kind,cut)
    def test_invalid_taps(self):
        for n in [0,4,4097,101.,True]:
            with self.subTest(n=n),self.assertRaises(ValueError): design_fir(self.fs,'lowpass',90,n)
    def test_short_waveform(self):
        with self.assertRaises(ValueError): apply_fir([1,2,3],design_fir(self.fs,'lowpass',90))
    def test_asymmetric(self):
        with self.assertRaises(ValueError): apply_fir(self.a,[1,2,3])
    def test_boundary(self):
        with self.assertRaises(ValueError): apply_fir(self.a,[.25,.5,.25],boundary='unknown')
    def test_no_mutation(self):
        x=self.a.copy(); h=design_fir(self.fs,'lowpass',90); saved=h.copy(); apply_fir(x,h); np.testing.assert_array_equal(x,self.a); np.testing.assert_array_equal(h,saved)

class WaveformConversionTests(unittest.TestCase):
    def setUp(self):
        self.fs=1024.; self.t=np.arange(1024)/self.fs; self.w=2*np.pi*32; self.x=np.sin(self.w*self.t); self.cos=np.cos(self.w*self.t)
    def test_derivative_phase(self): np.testing.assert_allclose(convert_waveform(self.x,self.fs,'mm','mm/s'),self.w*self.cos,atol=1e-9)
    def test_integral_phase(self): np.testing.assert_allclose(convert_waveform(self.w*self.cos,self.fs,'mm/s','mm'),self.x,atol=1e-11)
    def test_double_derivative(self): np.testing.assert_allclose(convert_waveform(self.x,self.fs,'m','m/s^2'),-self.w**2*self.x,atol=1e-7)
    def test_double_integral(self): np.testing.assert_allclose(convert_waveform(-self.w**2*self.x,self.fs,'m/s^2','m'),self.x,atol=1e-10)
    def test_scale(self): np.testing.assert_allclose(convert_waveform(self.x+2,self.fs,'in','mm'),(self.x+2)*25.4,atol=1e-11)
    def test_multitone(self):
        x=self.x+.3*np.sin(2*np.pi*80*self.t+.4); y=self.w*self.cos+.3*2*np.pi*80*np.cos(2*np.pi*80*self.t+.4); np.testing.assert_allclose(convert_waveform(x,self.fs,'mm','mm/s'),y,atol=1e-8)
    def test_dc_reject(self):
        with self.assertRaises(ValueError): convert_waveform(self.x+1,self.fs,'mm/s','mm')
    def test_dc_zero(self): np.testing.assert_allclose(convert_waveform(self.w*self.cos+1,self.fs,'mm/s','mm',dc='zero'),self.x,atol=1e-11)
    def test_nyquist_reject(self):
        with self.assertRaises(ValueError): convert_waveform((-1.)**np.arange(1024),self.fs,'mm','mm/s')
    def test_nyquist_zero(self): np.testing.assert_allclose(convert_waveform((-1.)**np.arange(1024),self.fs,'mm','mm/s',nyquist='zero'),0)
    def test_nyquist_even(self):
        x=(-1.)**np.arange(1024); np.testing.assert_allclose(convert_waveform(x,self.fs,'m','m/s^2'),-(np.pi*self.fs)**2*x)
    def test_odd_length(self):
        n=101; t=np.arange(n)/n; np.testing.assert_allclose(convert_waveform(np.sin(2*np.pi*7*t),n,'mm','mm/s'),2*np.pi*7*np.cos(2*np.pi*7*t),atol=1e-10)
    def test_low_bins(self):
        x=self.w*self.cos+2*np.pi*2*np.cos(2*np.pi*2*self.t); np.testing.assert_allclose(convert_waveform(x,self.fs,'mm/s','mm',minimum_hz=10),self.x,atol=1e-10)
    def test_invalid_input(self):
        for x,fs in [([1,2],1024),([1,2,np.nan],1024),([1,2,3],0),([1,2,3],float('inf')),([1,2,3j],1024)]:
            with self.subTest(fs=fs),self.assertRaises(ValueError): convert_waveform(x,fs,'mm','mm/s')
    def test_invalid_options(self):
        for kw in [{'dc':'ignore'},{'nyquist':'ignore'},{'minimum_hz':513}]:
            with self.subTest(kw=kw),self.assertRaises(ValueError): convert_waveform(self.x,self.fs,'mm','mm/s',**kw)
    def test_wrong_dimension(self):
        with self.assertRaises(ValueError): convert_waveform(self.x,self.fs,'Hz','mm')
    def test_overflow(self):
        with self.assertRaises(ValueError): convert_waveform(np.full(1024,1e308),self.fs,'m','mm')
