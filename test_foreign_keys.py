"""Regression P2-1: write connections enforce foreign keys; existing orphans are never auto-deleted."""
import sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import mhm

class ForeignKeys(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root = Path(t.name)
        self.db = self.root / 'd.sqlite'; self.wave = self.root / 'w.csv'; self.wave.write_text('value\n0\n1\n0\n-1\n')

    def _ingest(self, ts='2026-11-25T12:00:00-03:00'):
        return mhm.ingest(self.db, self.wave, 'A', 'H', 4, 'mm/s', ts, True)

    def test_write_connection_enforces_fk(self):
        self._ingest()
        with closing(mhm.connect(self.db)) as c:
            self.assertEqual(c.execute('PRAGMA foreign_keys').fetchone(), (1,))
            with self.assertRaises(sqlite3.IntegrityError), c:
                c.execute("INSERT INTO import_audit(measurement_id,source_name,sha256,byte_count,synthetic) VALUES(999,'x','y',1,1)")
        with closing(sqlite3.connect(self.db)) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM import_audit WHERE measurement_id=999').fetchone()[0], 0)

    def test_ingest_uses_enforcing_connection(self):
        seen = []
        real = mhm.connect
        def spy(db):
            c = real(db); seen.append(c.execute('PRAGMA foreign_keys').fetchone()[0]); return c
        with patch.object(mhm, 'connect', spy): self._ingest()
        self.assertEqual(seen, [1])

    def test_preexisting_orphan_is_kept_and_does_not_block_import(self):
        self._ingest()
        with closing(sqlite3.connect(self.db)) as c, c:   # plain connection: FK off, creates the legacy orphan
            c.execute("INSERT INTO import_audit(measurement_id,source_name,sha256,byte_count,synthetic) VALUES(999,'legacy','y',1,1)")
        self._ingest('2026-11-26T12:00:00-03:00')
        with closing(sqlite3.connect(self.db)) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM import_audit WHERE measurement_id=999').fetchone()[0], 1)
            self.assertEqual(c.execute('SELECT count(*) FROM measurements').fetchone()[0], 2)
            self.assertEqual(len(c.execute('PRAGMA foreign_key_check').fetchall()), 1)   # still reported, not deleted

if __name__ == '__main__': unittest.main()
