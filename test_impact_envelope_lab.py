import unittest
import numpy as np
from impact_envelope_lab import analytic_signal,envelope,envelope_analysis,impact_blocks,impact_spectrum

class EnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.fs=4096.; self.t=np.arange(4096)/self.fs
    def test_even_cos(self):
        a=2*np.pi*600*self.t
        np.testing.assert_allclose(analytic_signal(np.cos(a)),np.exp(1j*a),atol=1e-12)
    def test_odd_cos(self):
        a=2*np.pi*73*np.arange(999)/999
        np.testing.assert_allclose(analytic_signal(np.cos(a)),np.exp(1j*a),atol=1e-12)
    def test_dc(self): np.testing.assert_allclose(analytic_signal(np.full(33,-3.)),-3.)
    def test_nyquist(self): np.testing.assert_allclose(analytic_signal((-1.)**np.arange(32)),(-1.)**np.arange(32))
    def test_real_part(self):
        x=np.random.default_rng(63).normal(size=125)
        np.testing.assert_allclose(analytic_signal(x).real,x,atol=1e-14)
    def test_negative_carrier(self): np.testing.assert_allclose(envelope(-2*np.cos(2*np.pi*300*self.t)),2,atol=1e-12)
    def test_zero(self): np.testing.assert_array_equal(envelope(np.zeros(9)),0)
    def test_am_envelope(self):
        m=2+.4*np.cos(2*np.pi*35*self.t)
        np.testing.assert_allclose(envelope(m*np.cos(2*np.pi*600*self.t)),m,atol=1e-12)
    def test_demodulation(self):
        m=2+.4*np.cos(2*np.pi*35*self.t)
        x=m*np.cos(2*np.pi*600*self.t)+3*np.sin(2*np.pi*70*self.t)
        r=envelope_analysis(x,self.fs,[400,800],taps=201,boundary='wrap',window='rectangular')
        self.assertEqual(r['frequency_hz'][np.argmax(r['amplitude_peak'])],35)
        self.assertAlmostEqual(r['amplitude_peak'][35],.4,delta=.01)
    def test_trim(self):
        r=envelope_analysis(np.cos(2*np.pi*600*self.t),self.fs,[400,800],trim=100)
        self.assertEqual(len(r['envelope']),4096)
        self.assertAlmostEqual(r['frequency_hz'][1],self.fs/3896)
    def test_no_mutation(self):
        x=np.cos(2*np.pi*600*self.t); c=x.copy(); envelope_analysis(x,self.fs,[400,800]); np.testing.assert_array_equal(x,c)
    def test_bad_signals(self):
        for x in ([1,2],[[1,2,3]],[1,np.nan,3],[1,2,3j],[1,np.inf,3]):
            with self.subTest(x=x),self.assertRaises(ValueError): envelope(x)
    def test_bad_trim(self):
        for v in (-1,True,1.5,2047):
            with self.subTest(v=v),self.assertRaises(ValueError): envelope_analysis(self.t,self.fs,[400,800],trim=v)
    def test_bad_band(self):
        for v in ([800,400],[0,800],[400,2048]):
            with self.subTest(v=v),self.assertRaises(ValueError): envelope_analysis(self.t,self.fs,v)
    def test_short_filter(self):
        with self.assertRaises(ValueError): envelope_analysis(np.ones(10),self.fs,[400,800])
    def test_overflow(self):
        with self.assertRaises(ValueError): analytic_signal(np.full(8,1e308))

class ImpactTests(unittest.TestCase):
    def test_signed_peak_and_times(self):
        r=impact_blocks([1,-5,2,4,0,-3],100,3)
        np.testing.assert_array_equal(r['absolute_peak'],[5,4]);np.testing.assert_array_equal(r['signed_peak'],[-5,4]);np.testing.assert_array_equal(r['peak_sample'],[1,3]);np.testing.assert_allclose(r['peak_time_s'],[.01,.03]);np.testing.assert_allclose(r['block_start_s'],[0,.03]);self.assertAlmostEqual(r['block_rate_hz'],100/3)
    def test_ties(self): np.testing.assert_array_equal(impact_blocks([-3,3,0],100,3)['peak_sample'],[0])
    def test_drop(self):
        r=impact_blocks([1,2,3,4,100],100,2,tail='drop');self.assertEqual(r['discarded_samples'],1);np.testing.assert_array_equal(r['absolute_peak'],[2,4])
    def test_reject(self):
        with self.assertRaises(ValueError): impact_blocks([1,2,3,4,5],100,2)
    def test_block_one(self): np.testing.assert_array_equal(impact_blocks([-1,2,-3],100,1)['absolute_peak'],[1,2,3])
    def test_invalid(self):
        for v in (0,-1,True,1.5,4):
            with self.subTest(v=v),self.assertRaises(ValueError): impact_blocks([1,2,3],100,v)
    def test_invalid_tail(self):
        with self.assertRaises(ValueError): impact_blocks([1,2,3],100,1,tail='pad')
    def test_bad_rate(self):
        for fs in (0,-1,np.inf,np.nan):
            with self.subTest(fs=fs),self.assertRaises(ValueError): impact_blocks([1,2,3],fs,1)
    def test_pulse_train(self):
        x=np.zeros(4096);x[::128]=-3
        r=impact_spectrum(x,4096,8,window='rectangular'); f=r['frequency_hz'];a=r['amplitude_peak'];self.assertAlmostEqual(a[32],.375);self.assertEqual(f[-1],256);self.assertAlmostEqual(a[0],0)
    def test_modulated_pulses(self):
        fs=4096; b=8; t=np.arange(512)/(fs/b);x=np.zeros(4096);x[3::b]=-(2+.5*np.cos(2*np.pi*17*t));r=impact_spectrum(x,fs,b,window='rectangular');self.assertEqual(r['frequency_hz'][np.argmax(r['amplitude_peak'])],17);self.assertAlmostEqual(r['amplitude_peak'][17],.5)
    def test_constant_series(self): np.testing.assert_allclose(impact_spectrum(np.ones(64),64,4)['amplitude_peak'],0)
    def test_too_few_blocks(self):
        with self.assertRaises(ValueError): impact_spectrum(np.ones(9),64,3)
    def test_no_mutation(self):
        x=np.arange(20.);c=x.copy();r=impact_blocks(x,100,4);r['signed_peak'][:]=0;np.testing.assert_array_equal(x,c)
