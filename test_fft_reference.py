"""Independent analytical and direct-DFT references; synthetic signals only."""
import cmath
import math
import unittest
import numpy as np
from mhm import analyze

class FFTReference(unittest.TestCase):
    def test_direct_dft_even_and_odd(self):
        for n in (7, 8, 15, 16, 31, 32):
            with self.subTest(n=n):
                x = [math.sin(i * .71) + .3 * math.cos(i * 1.13) + 2 for i in range(n)]
                y = [v - math.fsum(x)/n for v in x]
                expected = []
                for k in range(n//2+1):
                    z = sum(v * cmath.exp(-2j*math.pi*k*j/n) for j,v in enumerate(y))
                    expected.append(abs(z)/n * (1 if k == 0 or 2*k == n else 2))
                m,f,a = analyze(x, 800)
                np.testing.assert_allclose(a, expected, atol=1e-12, rtol=1e-12)
                np.testing.assert_allclose(f, [800*k/n for k in range(n//2+1)])
                self.assertAlmostEqual(m['rms_ac'], math.sqrt(math.fsum(v*v for v in y)/n))
    def test_parseval(self):
        for n in (63,64):
            x = np.random.default_rng(42).normal(size=n) + 3
            m,_,a = analyze(x, 1024)
            power = sum(a[1:]**2)/2
            if n%2 == 0: power += a[-1]**2/2
            self.assertAlmostEqual(power, m['rms_ac']**2, places=12)
            self.assertAlmostEqual(m['rms']**2, power + float(x.mean())**2, places=12)
    def test_two_tones_with_offset(self):
        t = np.arange(1024)/1024
        m,f,a = analyze(4+2*np.sin(2*np.pi*40*t)+.5*np.cos(2*np.pi*120*t),1024)
        self.assertAlmostEqual(a[40],2)
        self.assertAlmostEqual(a[120],.5)
        self.assertAlmostEqual(m['rms'],math.sqrt(16+2+.125))
        self.assertEqual(m['dominant_hz'],40)
    def test_constant_decimal(self):
        m,_,a = analyze([.1]*7, 100)
        self.assertIsNone(m['dominant_hz'])
        self.assertEqual(m['rms_ac'],0)
        self.assertFalse(np.any(a))
