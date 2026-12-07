import unittest
import numpy as np
from unit_conversion_lab import convert_linear,convert_spectrum,sinusoidal_mode

class ConversionTests(unittest.TestCase):
    def test_inch(self): self.assertAlmostEqual(float(convert_linear(1,'in','mm')),25.4)
    def test_mil(self): self.assertAlmostEqual(float(convert_linear(1,'mil','um')),25.4)
    def test_gravity(self): self.assertAlmostEqual(float(convert_linear(1,'g','m/s^2')),9.80665)
    def test_speed(self): self.assertAlmostEqual(float(convert_linear(1,'in/s','mm/s')),25.4)
    def test_frequency(self): self.assertAlmostEqual(float(convert_linear(1800,'rpm','Hz')),30.)
    def test_roundtrip(self): np.testing.assert_allclose(convert_linear(convert_linear([1,2],'mm','in'),'in','mm'),[1,2])
    def test_incompatible(self):
        with self.assertRaises(ValueError): convert_linear(1,'mm','mm/s')
    def test_unknown(self):
        with self.assertRaises(ValueError): convert_linear(1,'unknown','mm')
    def test_nonfinite(self):
        with self.assertRaises(ValueError): convert_linear(float('nan'),'mm','m')
    def test_complex(self):
        with self.assertRaises(ValueError): convert_linear(1+2j,'mm','m')
    def test_velocity(self): np.testing.assert_allclose(convert_spectrum([10,20],[1,1],'mm','mm/s'),2*np.pi*np.array([10,20]))
    def test_acceleration(self): np.testing.assert_allclose(convert_spectrum([10],[1],'m','m/s^2'),[(20*np.pi)**2])
    def test_integrate(self): np.testing.assert_allclose(convert_spectrum([10],[20*np.pi],'mm/s','mm'),[1])
    def test_double_integrate(self): np.testing.assert_allclose(convert_spectrum([10],[(20*np.pi)**2],'m/s^2','m'),[1])
    def test_dc_reject(self):
        with self.assertRaises(ValueError): convert_spectrum([0,10],[1,2],'mm/s','mm')
    def test_dc_zero(self): np.testing.assert_allclose(convert_spectrum([0,10],[1,20*np.pi],'mm/s','mm',dc='zero'),[0,1])
    def test_dc_derivative(self): np.testing.assert_allclose(convert_spectrum([0,10],[9,1],'mm','mm/s'),[0,20*np.pi])
    def test_threshold(self): np.testing.assert_allclose(convert_spectrum([1,10],[2*np.pi,20*np.pi],'mm/s','mm',minimum_hz=5),[0,1])
    def test_bad_axis(self):
        with self.assertRaises(ValueError): convert_spectrum([2,1],[1,1],'mm','mm/s')
    def test_bad_amplitude(self):
        with self.assertRaises(ValueError): convert_spectrum([1],[-1],'mm','mm/s')
    def test_modes(self): np.testing.assert_allclose(sinusoidal_mode([2*np.sqrt(2)],'peak','rms'),[2])
    def test_pp(self): np.testing.assert_allclose(sinusoidal_mode([4],'peak_to_peak','peak'),[2])
    def test_overflow(self):
        with self.assertRaises(ValueError): convert_linear(1e308,'m','um')
