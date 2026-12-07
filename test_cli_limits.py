"""Regression P2-3 (CLI must not overwrite) and P2-4 (bounded direct import)."""
import sqlite3, subprocess, sys, tempfile, unittest
from contextlib import closing
from pathlib import Path
import mhm, scalar_history

ROOT = Path(__file__).resolve().parent
ARGS = ['--asset', 'A', '--point', 'H', '--fs', '4', '--unit', 'mm/s', '--timestamp', '2026-11-25T12:00:00-03:00', '--synthetic']

class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root = Path(t.name)
        self.wave = self.root / 'w.csv'; self.wave.write_text('value\n0\n1\n0\n-1\n')

    def cli(self, *extra, db=None):
        return subprocess.run([sys.executable, str(ROOT / 'mhm.py'), str(self.wave), '--db', str(db or self.root / 'd.sqlite'), *ARGS, *extra],
                              capture_output=True, text=True, cwd=self.root)

class CliNoOverwrite(Base):
    def test_existing_spectrum_is_preserved_and_db_untouched(self):
        out = self.root / 'spec.csv'; out.write_bytes(b'keep'); db = self.root / 'd.sqlite'
        r = self.cli('--spectrum', str(out))
        self.assertNotEqual(r.returncode, 0); self.assertEqual(out.read_bytes(), b'keep')
        self.assertFalse(db.exists())            # refused before any database write
        self.assertNotIn('Traceback', r.stderr)

    def test_new_spectrum_is_written(self):
        out = self.root / 'spec.csv'; r = self.cli('--spectrum', str(out))
        self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue(out.read_text().startswith('frequency_hz,peak_amplitude'))

class BoundedImport(Base):
    def _big(self):
        big = self.root / 'big.csv'
        with open(big, 'wb') as f: f.truncate(mhm.MAX_INPUT_BYTES + 1)
        return big

    def test_waveform_over_limit_rejected_before_reading(self):
        db = self.root / 'd.sqlite'
        with self.assertRaisesRegex(ValueError, 'limite'):
            mhm.ingest(db, self._big(), 'A', 'H', 4, 'mm/s', '2026-11-25T12:00:00-03:00', True)
        self.assertFalse(db.exists())

    def test_scalar_over_limit_rejected(self):
        db = self.root / 'd.sqlite'
        with self.assertRaisesRegex(ValueError, 'limite'): scalar_history.ingest_scalars(db, self._big())
        self.assertFalse(db.exists())

    def test_cli_reports_limit_without_traceback(self):
        r = subprocess.run([sys.executable, str(ROOT / 'mhm.py'), str(self._big()), '--db', str(self.root / 'd.sqlite'), *ARGS, '--spectrum', str(self.root / 's.csv')],
                           capture_output=True, text=True, cwd=self.root)
        self.assertNotEqual(r.returncode, 0); self.assertNotIn('Traceback', r.stderr); self.assertIn('limite', r.stderr)

if __name__ == '__main__': unittest.main()
