"""Synthetic demonstration database: deterministic, clearly synthetic, auditable, no overwrite."""
import hashlib, sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
import demo_data
from audit import verify
from history import history, trend
from backup import snapshot

SMALL = dict(days=6, samples=1024)

class Demo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.root = Path(cls.tmp.name)
        cls.db = cls.root / 'demo.sqlite'; cls.rep = demo_data.build(cls.db, **SMALL)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_everything_is_synthetic_and_audit_ok(self):
        self.assertTrue(all(r['synthetic'] for r in history(self.db, synthetic=True)))
        self.assertEqual(history(self.db, synthetic=False), [])
        res = verify(self.db); self.assertTrue(res); self.assertTrue(all(r['status'] == 'ok' for r in res))

    def test_counts_and_structure(self):
        rows = history(self.db, synthetic=True)
        self.assertEqual(len(rows), self.rep['measurements']); self.assertEqual(self.rep['measurements'], len(demo_data.POINTS) * SMALL['days'])
        with closing(sqlite3.connect(self.db)) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM scalar_history WHERE synthetic=1').fetchone()[0], self.rep['scalars'])
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone(), ('ok',))

    def test_deterministic_same_seed_same_bytes(self):
        other = self.root / 'again.sqlite'; demo_data.build(other, **SMALL)
        def digest(p):
            with closing(sqlite3.connect(p)) as c: return hashlib.sha256(repr(c.execute('SELECT asset,point,timestamp,sha256 FROM measurements ORDER BY id').fetchall()).encode()).hexdigest()
        self.assertEqual(digest(self.db), digest(other))

    def test_faulty_bearing_trends_up_and_crosses_limits_while_healthy_stays_normal(self):
        rows = history(self.db, synthetic=True); lim = demo_data.LIMITS
        bad = trend(rows, *demo_data.FAULT_POINT, 'mm/s', lim['warning'], lim['danger']); rms = [r['rms'] for r in bad]
        self.assertGreater(rms[-1], rms[0] * 3); self.assertEqual(bad[0]['alarm'], 'NORMAL'); self.assertEqual(bad[-1]['alarm'], 'CRITICO')
        self.assertEqual([r['alarm'] for r in bad], sorted((r['alarm'] for r in bad), key=['NORMAL', 'ATENCAO', 'CRITICO'].index))  # never improves
        good = trend(rows, *demo_data.HEALTHY_POINT, 'mm/s', lim['warning'], lim['danger']); self.assertTrue(all(r['alarm'] == 'NORMAL' for r in good))

    def test_default_size_shows_attention_before_critical(self):
        d = self.root / 'full.sqlite'; demo_data.build(d, samples=1024); lim = demo_data.LIMITS
        states = [r['alarm'] for r in trend(history(d, synthetic=True), *demo_data.FAULT_POINT, 'mm/s', lim['warning'], lim['danger'])]
        self.assertEqual(states[0], 'NORMAL'); self.assertIn('ATENCAO', states); self.assertEqual(states[-1], 'CRITICO')
        self.assertLess(states.index('ATENCAO'), states.index('CRITICO'))

    def test_never_overwrites_and_cleans_up_on_failure(self):
        self.assertRaises(FileExistsError, demo_data.build, self.db, **SMALL)
        self.assertFalse(list(self.root.glob('.mhm-demo-*')))

    def test_backup_restore_roundtrip(self):
        out = self.root / 'bk.sqlite'; snapshot(self.db, out); self.assertTrue(all(r['status'] == 'ok' for r in verify(out)))

    def test_rejects_absurd_sizes(self):
        for kw in (dict(days=0), dict(days=400), dict(samples=100), dict(samples=1000), dict(samples=1 << 20)):
            with self.subTest(kw), self.assertRaises(ValueError): demo_data.build(self.root / 'x.sqlite', **{**SMALL, **kw})

if __name__ == '__main__': unittest.main()
