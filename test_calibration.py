"""Calibration: raw sensor output -> engineering units. Known vectors; no physical validation is claimed."""
import json, unittest
import numpy as np
from calibration import Calibration, apply_calibration, CAL_LABEL

class Cal(unittest.TestCase):
    def test_mv_per_g(self):  # 100 mV/g: 0.1 V = 1 g
        c = Calibration(sensitivity=100, sensor_unit='mV', eng_unit='g', origin='folha_de_dados')
        np.testing.assert_allclose(apply_calibration([0.0, 100.0, 250.0], c).values, [0, 1, 2.5])

    def test_volts_input_with_mv_sensitivity_is_not_confused(self):
        c = Calibration(sensitivity=100, sensor_unit='V', eng_unit='g', origin='declarada')  # 100 V/g (!), explicit
        np.testing.assert_allclose(apply_calibration([100.0], c).values, [1.0])

    def test_offset_and_gain(self):  # 2.5 V bias, amplifier gain 10, 10 mV/(mm/s)... sensitivity per eng unit AFTER gain removal
        c = Calibration(sensitivity=0.01, sensor_unit='V', eng_unit='mm/s', offset=2.5, gain=10.0, origin='declarada')
        # raw = 2.5 + 10 * 0.01 * v   ->  v = (raw-2.5)/10/0.01
        np.testing.assert_allclose(apply_calibration([2.5, 2.6, 2.4], c).values, [0, 1, -1], atol=1e-12)

    def test_counts_need_explicit_volts_per_count(self):
        with self.assertRaises(ValueError): Calibration(sensitivity=100, sensor_unit='counts', eng_unit='g', origin='declarada')
        c = Calibration(sensitivity=0.1, sensor_unit='counts', volts_per_count=0.001, eng_unit='g', origin='declarada')  # 0.1 V/g, 1 mV/count
        np.testing.assert_allclose(apply_calibration([100, 200], c).values, [1, 2])

    def test_target_unit_conversion_uses_unit_table(self):
        c = Calibration(sensitivity=100, sensor_unit='mV', eng_unit='g', origin='folha_de_dados')
        r = apply_calibration([100.0], c, target_unit='m/s^2'); self.assertAlmostEqual(float(r.values[0]), 9.80665); self.assertEqual(r.unit, 'm/s^2')
        with self.assertRaises(ValueError): apply_calibration([100.0], c, target_unit='mm')   # incompatible dimension

    def test_rejects_bad_parameters(self):
        base = dict(sensitivity=100, sensor_unit='mV', eng_unit='g', origin='declarada')
        for bad in (dict(sensitivity=0), dict(sensitivity=-1), dict(sensitivity=float('nan')), dict(gain=0), dict(gain=float('inf')),
                    dict(offset=float('nan')), dict(eng_unit='furlong'), dict(sensor_unit='A'), dict(origin='')):
            with self.subTest(bad), self.assertRaises(ValueError): Calibration(**{**base, **bad})
        c = Calibration(**base)
        for raw in ([float('nan')], [float('inf')], [[1, 2]], [], [1j]):
            with self.subTest(raw), self.assertRaises(ValueError): apply_calibration(raw, c)

    def test_result_is_always_labelled_not_physically_validated(self):
        r = apply_calibration([1.0], Calibration(sensitivity=100, sensor_unit='mV', eng_unit='g', origin='certificado_de_calibracao'))
        self.assertFalse(r.metadata['validated_physically']); self.assertIn('NAO VALIDADO FISICAMENTE', CAL_LABEL)
        self.assertEqual(r.metadata['calibration']['origin'], 'certificado_de_calibracao'); self.assertEqual(r.unit, 'g')

    def test_roundtrip_and_fingerprint(self):
        c = Calibration(sensitivity=100, sensor_unit='mV', eng_unit='g', origin='folha_de_dados', note='ponto 1H')
        c2 = Calibration.from_dict(json.loads(json.dumps(c.to_dict()))); self.assertEqual(c, c2); self.assertEqual(c.fingerprint(), c2.fingerprint())
        self.assertNotEqual(c.fingerprint(), Calibration(sensitivity=101, sensor_unit='mV', eng_unit='g', origin='folha_de_dados', note='ponto 1H').fingerprint())
        with self.assertRaises(ValueError): Calibration.from_dict({**c.to_dict(), 'format': 99})
        with self.assertRaises(ValueError): Calibration.from_dict({**c.to_dict(), 'extra': 1})

    def test_input_not_mutated(self):
        raw = np.array([100.0, 200.0]); keep = raw.copy()
        apply_calibration(raw, Calibration(sensitivity=100, sensor_unit='mV', eng_unit='g', origin='declarada')); np.testing.assert_array_equal(raw, keep)

if __name__ == '__main__': unittest.main()
