"""Regression P1-4: every displayed spectral amplitude states window, estimator and convention."""
import json, tempfile, unittest
from pathlib import Path
import numpy as np
import spectrum_lab
from spectrum_lab import amplitude_label, SCALLOPING_NOTE, spectrum
from mhm import ingest, analyze
import dashboard, technical_report

class Labels(unittest.TestCase):
    def test_label_names_window_convention_and_unit(self):
        lab = amplitude_label('hann', 'mm/s')
        for word in ('hann', 'pico', 'mm/s'): self.assertIn(word, lab)
        self.assertIn('retangular', amplitude_label('rectangular', 'g'))
        with self.assertRaises(ValueError): amplitude_label('inexistente', 'g')

    def test_note_matches_measured_scalloping(self):
        # 2.0 peak, half a bin off the grid: rectangular reads ~1.279 (-36 %), flattop ~1.998.
        n, fs = 1024, 1024.0; t = np.arange(n) / fs; x = 2.0 * np.sin(2 * np.pi * 100.5 * t)
        rect = spectrum(x, fs, 'rectangular')[1].max(); flat = spectrum(x, fs, 'flattop')[1].max()
        self.assertAlmostEqual(rect, 1.279, places=2); self.assertAlmostEqual(flat, 2.0, delta=0.01)
        self.assertIn('36', SCALLOPING_NOTE); self.assertIn('janela', SCALLOPING_NOTE)

    def test_dashboard_and_report_carry_the_note(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); db = root / 'd.sqlite'; w = root / 'w.csv'
            w.write_text('value\n' + '\n'.join(str(v) for v in np.sin(np.arange(64) * 0.4)) + '\n')
            ingest(db, w, 'A', 'H', 64, 'mm/s', '2026-11-25T12:00:00-03:00', True)
            self.assertIn('scalloping', dashboard.render(db, True))
            rep = technical_report.build_report(db, asset='A', point='H', unit='mm/s', synthetic=True)
            self.assertIn('scalloping', rep['method']); self.assertIn('retangular', rep['method'])

if __name__ == '__main__': unittest.main()
