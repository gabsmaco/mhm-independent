"""Synthetic vectors at DC and Nyquist for spectrum_lab (peak convention, coherent-gain correction)."""
import unittest
import numpy as np
from spectrum_lab import spectrum

N, FS = 64, 64.0
T = np.arange(N) / FS

class Edges(unittest.TestCase):
    def test_dc_kept_is_exact_in_bin0_for_every_window(self):
        for kind in ('rectangular', 'hann', 'hamming', 'flattop'):
            with self.subTest(kind):
                f, a, _ = spectrum(np.full(N, 3.0), FS, kind, remove_dc=False)
                self.assertAlmostEqual(a[0], 3.0, places=9)

    def test_dc_removed_gives_zero_spectrum(self):
        for kind in ('rectangular', 'hann', 'flattop'):
            with self.subTest(kind):
                self.assertTrue(np.all(spectrum(np.full(N, 3.0), FS, kind)[1] == 0))
                # tone on top of DC: DC removal keeps the tone amplitude and empties bin 0
                f, a, _ = spectrum(2 * np.sin(2 * np.pi * 8 * T) + 1, FS, kind)
                self.assertAlmostEqual(a[8], 2.0, delta=2e-3); self.assertLess(a[0], 3e-4)

    def test_nyquist_tone_exact_with_rectangular_window(self):
        f, a, _ = spectrum(1.5 * np.cos(np.pi * np.arange(N)), FS, 'rectangular', remove_dc=False)
        self.assertEqual(f[-1], FS / 2); self.assertAlmostEqual(a[-1], 1.5, places=9); self.assertAlmostEqual(a[:-1].max(), 0, places=9)

    def test_nyquist_tone_known_limitation_with_windows(self):
        # KNOWN LIMITATION (documented, not a FFT error): a tone exactly at Nyquist reads correctly in the last
        # bin, but its leakage into bin N/2-1 receives the one-sided x2 weight, so that neighbour reads HIGHER
        # than the true amplitude and wins argmax (dominant frequency off by one bin). Measured for a 1.5 tone: hann
        # 1.535, flattop 2.905; hamming 1.305 (no misidentification). Affects only tones within ~1 bin of Nyquist.
        for kind in ('hann', 'flattop'):
            with self.subTest(kind):
                f, a, _ = spectrum(1.5 * np.cos(np.pi * np.arange(N)), FS, kind, remove_dc=False)
                self.assertAlmostEqual(a[-1], 1.5, places=9)
                self.assertEqual(int(np.argmax(a)), N // 2 - 1); self.assertGreater(a[N // 2 - 1], a[-1])

    def test_parseval_total_power_independent_of_window_for_on_grid_tone(self):
        x = 2 * np.sin(2 * np.pi * 8 * T)
        for kind in ('rectangular', 'hann', 'hamming', 'flattop'):
            with self.subTest(kind):
                f, a, psd = spectrum(x, FS, kind)
                self.assertAlmostEqual(np.sum(psd) * (FS / N), 2.0, delta=0.02)   # RMS^2 = 2.0

if __name__ == '__main__': unittest.main()
