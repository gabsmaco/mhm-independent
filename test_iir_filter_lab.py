import unittest
import numpy as np
from iir_filter_lab import design_iir, response_iir, apply_iir

class IIRTests(unittest.TestCase):
    fs=1024.
    def test_butterworth_theory(self):
        f=np.array([20.,90.,180.,300.,450.]); ratio=np.tan(np.pi*f/self.fs)/np.tan(np.pi*90/self.fs)
        for order in (2,4,6,8):
            for kind in ('lowpass','highpass'):
                expected=1/np.sqrt(1+(ratio if kind=='lowpass' else 1/ratio)**(2*order))
                np.testing.assert_allclose(abs(response_iir(design_iir(self.fs,kind,90,order),self.fs,f)),expected,atol=1e-12)
    def test_lowpass_endpoints(self):
        np.testing.assert_allclose(abs(response_iir(design_iir(self.fs,'lowpass',90),self.fs,[0,512])),[1,0],atol=1e-12)
    def test_highpass_endpoints(self):
        np.testing.assert_allclose(abs(response_iir(design_iir(self.fs,'highpass',90),self.fs,[0,512])),[0,1],atol=1e-12)
    def test_bandpass_cascade(self):
        f=np.arange(513); b=design_iir(self.fs,'bandpass',[90,250]); h=response_iir(b,self.fs,f)
        np.testing.assert_allclose(h,response_iir(design_iir(self.fs,'highpass',90),self.fs,f)*response_iir(design_iir(self.fs,'lowpass',250),self.fs,f),atol=1e-12)
        self.assertLess(abs(h[10]),.001); self.assertGreater(abs(h[160]),.99); self.assertLess(abs(h[480]),.001)
    def test_step(self):
        y,_=apply_iir(np.ones(2048),design_iir(self.fs,'lowpass',90)); self.assertAlmostEqual(y[-1],1,places=12); self.assertLess(y[0],.1)
    def test_highpass_step(self):
        y,_=apply_iir(np.ones(2048),design_iir(self.fs,'highpass',90)); self.assertAlmostEqual(y[-1],0,places=12)
    def test_steady_phase(self):
        f=70; t=np.arange(4096)/self.fs; s=design_iir(self.fs,'lowpass',90,6); h=response_iir(s,self.fs,[f])[0]; y,_=apply_iir(np.cos(2*np.pi*f*t),s)
        np.testing.assert_allclose(y[1024:],np.real(h*np.exp(2j*np.pi*f*t[1024:])),atol=1e-11)
    def test_streaming(self):
        x=np.random.default_rng(15).normal(size=999); s=design_iir(self.fs,'bandpass',[90,250],8); y,z=apply_iir(x,s); a,za=apply_iir(x[:17],s); b,zb=apply_iir(x[17:],s,state=za)
        np.testing.assert_array_equal(y,np.r_[a,b]); np.testing.assert_array_equal(z,zb)
    def test_impulse(self):
        s=design_iir(self.fs,'lowpass',90); y,_=apply_iir(np.r_[1.,np.zeros(4095)],s); self.assertAlmostEqual(y.sum(),1,places=12)
    def test_no_mutation(self):
        s=design_iir(self.fs,'lowpass',90); x=np.arange(10.); z=np.ones((2,2)); xc=x.copy(); sc=s.copy(); zc=z.copy(); apply_iir(x,s,state=z); np.testing.assert_array_equal(x,xc); np.testing.assert_array_equal(s,sc); np.testing.assert_array_equal(z,zc)
    def test_invalid_design(self):
        for k,c,o in [('lowpass',0,4),('highpass',512,4),('bandpass',[250,90],4),('lowpass',90,3),('lowpass',90,True),('x',90,4),('lowpass',1e-100,4)]:
            with self.subTest(k=k,c=c,o=o),self.assertRaises(ValueError): design_iir(self.fs,k,c,o)
    def test_unstable(self):
        with self.assertRaises(ValueError): apply_iir([1,2],[[1,0,0,1,-2,1]])
    def test_invalid_input(self):
        s=design_iir(self.fs,'lowpass',90)
        for x in ([],[np.nan],[[1,2]],[1j]):
            with self.subTest(x=x),self.assertRaises(ValueError): apply_iir(x,s)
    def test_invalid_state(self):
        with self.assertRaises(ValueError): apply_iir([1,2],design_iir(self.fs,'lowpass',90),state=[1,2])
    def test_invalid_response(self):
        with self.assertRaises(ValueError): response_iir(design_iir(self.fs,'lowpass',90),self.fs,[513])
