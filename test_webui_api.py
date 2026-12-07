"""Read-only JSON API for the local web UI: bounded payloads, origin/unit/window always present, no writes."""
import json, math, sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
import numpy as np
import demo_data
from webui import api

class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.db = Path(cls.tmp.name) / 'demo.sqlite'; demo_data.build(cls.db, days=6, samples=2048)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_tree_lists_every_point_with_origin_and_counts(self):
        t = api.tree(self.db, True)
        self.assertEqual(t['origin'], 'synthetic'); self.assertEqual(len(t['items']), len(demo_data.POINTS))
        it = next(i for i in t['items'] if (i['asset'], i['point']) == demo_data.FAULT_POINT)
        self.assertEqual((it['unit'], it['count']), ('mm/s', 6)); self.assertIn('last_rms', it)
        json.dumps(t, allow_nan=False)

    def test_tree_wrong_origin_is_empty_not_mixed(self):
        self.assertEqual(api.tree(self.db, False)['items'], [])

    def test_trend_with_limits_marks_alarm_and_never_mixes(self):
        lim = demo_data.LIMITS
        s = api.trend(self.db, *demo_data.FAULT_POINT, 'mm/s', True, lim['warning'], lim['danger'])
        self.assertEqual(s['rows'][0]['alarm'], 'NORMAL'); self.assertEqual(s['rows'][-1]['alarm'], 'CRITICO')
        self.assertEqual(s['limits'], {'warning': 3.0, 'danger': 5.0, 'metric': 'rms', 'source': 'operador'})
        self.assertEqual(api.trend(self.db, *demo_data.FAULT_POINT, 'mm/s', True)['rows'][0]['alarm'], 'NAO_CONFIGURADO')
        with self.assertRaises(ValueError): api.trend(self.db, *demo_data.FAULT_POINT, 'mm/s', True, 5.0, 3.0)

    def _first_id(self): return api.trend(self.db, *demo_data.HEALTHY_POINT, 'mm/s', True)['rows'][0]['id']

    def test_waveform_is_bounded_envelope_that_keeps_extremes(self):
        w = api.waveform(self.db, self._first_id(), True, max_points=200)
        self.assertLessEqual(len(w['t']), 200); self.assertEqual(len(w['t']), len(w['min'])); self.assertEqual(len(w['t']), len(w['max']))
        self.assertEqual((w['samples'], w['unit'], w['origin']), (2048, 'mm/s', 'synthetic'))
        fs, y, _u = api._load(self.db, w['id'], True)
        self.assertAlmostEqual(min(w['min']), float(y.min())); self.assertAlmostEqual(max(w['max']), float(y.max()))

    def test_spectrum_has_window_label_and_keeps_the_peak(self):
        mid = self._first_id()
        for kind in ('rectangular', 'hann', 'flattop'):
            with self.subTest(kind):
                s = api.spectrum(self.db, mid, True, kind, max_points=100)
                self.assertLessEqual(len(s['f']), 100); self.assertIn('FFT janela', s['label']); self.assertEqual(s['window'], kind)
                fs, y, _u = api._load(self.db, mid, True)
                from spectrum_lab import spectrum
                self.assertAlmostEqual(max(s['a']), float(spectrum(y, fs, kind)[1].max()))
        self.assertIn('scalloping', api.spectrum(self.db, mid, True, 'hann')['note'])

    def test_validation(self):
        mid = self._first_id()
        for call in (lambda: api.spectrum(self.db, mid, True, 'blackman'), lambda: api.waveform(self.db, mid, True, max_points=1),
                     lambda: api.waveform(self.db, mid, True, max_points=10**7), lambda: api.waveform(self.db, 99999, True),
                     lambda: api.waveform(self.db, mid, False), lambda: api.trend(self.db, 'x', 'y', 'mm/s', True, float('nan'), 5.0)):
            with self.assertRaises(ValueError): call()

    def test_api_never_writes(self):
        before = self.db.read_bytes(); mid = self._first_id()
        api.tree(self.db, True); api.waveform(self.db, mid, True); api.spectrum(self.db, mid, True, 'hann')
        self.assertEqual(self.db.read_bytes(), before)

    def test_missing_or_foreign_db_gives_clean_error(self):
        other = Path(self.tmp.name) / 'o.db'
        with closing(sqlite3.connect(other)) as c, c: c.execute('CREATE TABLE x(a)')
        for p in (Path(self.tmp.name) / 'nada.sqlite', other):
            with self.assertRaises(ValueError): api.tree(p, True)

if __name__ == '__main__': unittest.main()
