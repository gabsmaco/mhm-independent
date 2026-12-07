"""Regression P1-3: backup must work for every MHM database shape, not only waveform ones."""
import sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
from backup import snapshot
from mhm import ingest
from scalar_history import ingest_scalars

SCALAR_CSV = ('asset,point,timestamp,unit,metric,value,synthetic\n'
              'A,H,2026-11-25T12:00:00-03:00,mm/s,rms,1.5,true\n')

class BackupAllShapes(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root = Path(t.name)

    def _scalar_db(self, name='scalar.db'):
        db = self.root / name; csv = self.root / 'h.csv'; csv.write_text(SCALAR_CSV)
        ingest_scalars(db, csv)
        return db

    def _wave_db(self, name='wave.db'):
        db = self.root / name; wave = self.root / 'w.csv'; wave.write_text('value\n0\n1\n0\n-1\n')
        ingest(db, wave, 'A', 'H', 4, 'mm/s', '2026-11-25T12:00:00-03:00', True)
        return db

    def _count(self, path, table):
        with closing(sqlite3.connect(path)) as c:
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone(), ('ok',))
            return c.execute(f'SELECT count(*) FROM {table}').fetchone()[0]

    def test_scalar_only(self):
        db = self._scalar_db(); before = db.read_bytes(); out = self.root / 'b.sqlite'
        snapshot(db, out)
        self.assertEqual(self._count(out, 'scalar_history'), 1)
        self.assertEqual(db.read_bytes(), before)

    def test_mixed(self):
        db = self._wave_db(); csv = self.root / 'h.csv'; csv.write_text(SCALAR_CSV)
        ingest_scalars(db, csv); out = self.root / 'b.sqlite'
        snapshot(db, out)
        self.assertEqual(self._count(out, 'measurements'), 1)
        self.assertEqual(self._count(out, 'scalar_history'), 1)

    def test_restore_scalar_to_new_destination(self):
        out = self.root / 'b.sqlite'; snapshot(self._scalar_db(), out)
        restored = self.root / 'restored.sqlite'; snapshot(out, restored)
        self.assertEqual(self._count(restored, 'scalar_history'), 1)

    def test_arbitrary_sqlite_still_rejected(self):
        db = self.root / 'other.db'
        with closing(sqlite3.connect(db)) as c, c: c.execute('CREATE TABLE contatos(x)')
        out = self.root / 'b.sqlite'
        with self.assertRaises(ValueError): snapshot(db, out)
        self.assertFalse(out.exists()); self.assertFalse(list(self.root.glob('.mhm-backup-*')))

    def test_empty_sqlite_rejected(self):
        db = self.root / 'empty.db'; sqlite3.connect(db).close()
        with self.assertRaises(ValueError): snapshot(db, self.root / 'b.sqlite')

    def test_explicit_required_table_still_enforced(self):
        db = self._scalar_db(); out = self.root / 'b.sqlite'
        with self.assertRaises(ValueError): snapshot(db, out, required_table='measurements')
        self.assertFalse(out.exists())

if __name__ == '__main__': unittest.main()
