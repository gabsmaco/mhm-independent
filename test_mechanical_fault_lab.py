import unittest
import numpy as np
from mechanical_fault_lab import bearing_frequencies, gear_frequencies, harmonics, sidebands, match_peak
from spectrum_lab import spectrum

class MechanicalTests(unittest.TestCase):
    def test_bearing_known_geometry(self):
        r=bearing_frequencies(1800,8,10,50); expected={'shaft':30,'FTF':12,'BPFO':96,'BPFI':144,'BSF':72}
        for k,v in expected.items(): self.assertAlmostEqual(r[k],v)
    def test_bearing_contact_angle(self):
        r=bearing_frequencies(1800,8,10,50,60); self.assertAlmostEqual(r['BPFO'],108); self.assertAlmostEqual(r['BPFI'],132); self.assertAlmostEqual(r['BSF'],74.25)
    def test_bearing_identity(self):
        r=bearing_frequencies(1234,13,8,60,25); self.assertAlmostEqual(r['BPFO']+r['BPFI'],13*r['shaft']); self.assertAlmostEqual(r['FTF']*13,r['BPFO'])
    def test_bearing_scale(self):
        self.assertEqual(bearing_frequencies(1800,8,10,50),bearing_frequencies(1800,8,1,5))
    def test_bad_bearing(self):
        for args in ((0,8,10,50),(1800,1,10,50),(1800,8,50,50),(1800,8,10,50,90),(1800,8,10,50,float('nan')),(1800,True,10,50)):
            with self.subTest(args=args),self.assertRaises(ValueError): bearing_frequencies(*args)
    def test_gear_mesh(self):
        self.assertEqual(gear_frequencies(1800,20,60),{'driving_shaft':30,'driven_shaft':10,'gear_mesh':600})
    def test_bad_gear(self):
        with self.assertRaises(ValueError): gear_frequencies(1800,0,60)
    def test_harmonics(self): np.testing.assert_array_equal(harmonics(30,4),[30,60,90,120])
    def test_sidebands(self): np.testing.assert_array_equal(sidebands(600,30,2),[540,570,600,630,660])
    def test_positive_sidebands(self): np.testing.assert_array_equal(sidebands(10,10,2),[10,20,30])
    def test_synthetic_fault_peak(self):
        f0=bearing_frequencies(1800,8,10,50)['BPFO']; fs=1024; t=np.arange(fs)/fs; f,a,_=spectrum(2*np.sin(2*np.pi*f0*t)+.2*np.sin(2*np.pi*30*t),fs,'rectangular'); m=match_peak(f,a,f0,1); self.assertEqual(m['bin_hz'],96); self.assertAlmostEqual(m['amplitude'],2)
    def test_out_of_range(self): self.assertIsNone(match_peak([0,1,2],[0,1,0],2.1,1))
    def test_no_match(self): self.assertIsNone(match_peak([0,2,4],[0,1,0],3,.1))
    def test_tie(self): self.assertEqual(match_peak([0,1,2],[0,3,3],1.5,1)['bin_hz'],1)
    def test_invalid_spectrum(self):
        for f,a in (([0,2,1],[0,1,2]),([0,1],[0,-1]),([0,1],[0]),([0,1],[0,np.inf])):
            with self.subTest(f=f,a=a),self.assertRaises(ValueError): match_peak(f,a,1,.1)
