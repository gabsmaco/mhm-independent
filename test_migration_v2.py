"""Schema v2 (P1-1/P1-2): UTC timestamps + original kept, one user_version for the whole database."""
import json, sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
import migration_v2 as m2
from backup import snapshot
from history import history
from mhm import ingest
from scalar_history import ingest_scalars

CSV = 'asset,point,timestamp,unit,metric,value,synthetic\nA,H,2026-11-25T12:00:00-03:00,mm/s,rms,1.5,true\n'

class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root = Path(t.name)
        self.db = self.root / 'src.sqlite'; self.wave = self.root / 'w.csv'; self.wave.write_text('value\n0\n1\n0\n-1\n')
        self.out = self.root / 'v2.sqlite'

    def put(self, ts, wave=None):
        return ingest(self.db, wave or self.wave, 'A', 'H', 4, 'mm/s', ts, True)[0]

    def q(self, path, sql, *a):
        with closing(sqlite3.connect(path)) as c: return c.execute(sql, a).fetchall()


class V2(Base):
    def test_normalizes_keeps_original_and_bumps_version(self):
        self.put('2026-11-25T12:00:00-03:00')
        src_bytes = self.db.read_bytes()
        rep = m2.migrate_v2(self.db, self.out)
        self.assertEqual(rep['normalized'], 1)
        self.assertEqual(self.q(self.out, 'SELECT timestamp,timestamp_original FROM measurements'),
                         [('2026-11-25T15:00:00+00:00', '2026-11-25T12:00:00-03:00')])
        self.assertEqual(self.q(self.out, 'PRAGMA user_version'), [(2,)])
        self.assertEqual(self.db.read_bytes(), src_bytes)             # source untouched = rollback
        self.assertEqual(self.q(self.out, 'PRAGMA integrity_check'), [('ok',)])

    def test_payload_bytes_and_ids_preserved(self):
        self.put('2026-11-25T12:00:00-03:00'); self.put('2026-11-26T12:00:00Z')
        before = self.q(self.db, 'SELECT id,waveform,metrics,sha256,fs,unit,synthetic FROM measurements ORDER BY id')
        m2.migrate_v2(self.db, self.out)
        self.assertEqual(self.q(self.out, 'SELECT id,waveform,metrics,sha256,fs,unit,synthetic FROM measurements ORDER BY id'), before)
        self.assertEqual(self.q(self.out, 'SELECT count(*) FROM import_audit'), [(2,)])

    def test_collisions_are_reported_not_removed_and_nothing_is_published(self):
        for ts in ('2026-11-25T12:00:00-03:00', '2026-11-25T15:00:00+00:00', '2026-11-25T15:00:00Z'): self.put(ts)
        with self.assertRaises(m2.CollisionError) as cm: m2.migrate_v2(self.db, self.out)
        rep = cm.exception.report
        self.assertEqual(len(rep['collisions']), 1); self.assertEqual(sorted(rep['collisions'][0]['ids']), [1, 2, 3])
        self.assertFalse(self.out.exists()); self.assertEqual(self.q(self.db, 'SELECT count(*) FROM measurements'), [(3,)])
        self.assertEqual(m2.plan(self.db)['collisions'], rep['collisions'])   # read-only preview gives the same report

    def test_invalid_timestamp_blocks(self):
        self.put('2026-11-25T12:00:00-03:00')
        with closing(sqlite3.connect(self.db)) as c, c: c.execute("UPDATE measurements SET timestamp='ontem'")
        with self.assertRaises(m2.CollisionError) as cm: m2.migrate_v2(self.db, self.out)
        self.assertEqual(cm.exception.report['invalid'][0]['id'], 1); self.assertFalse(self.out.exists())

    def test_mixed_database_migrates_both_tables_with_one_version(self):
        self.put('2026-11-25T12:00:00-03:00'); csv = self.root / 'h.csv'; csv.write_text(CSV); ingest_scalars(self.db, csv)
        m2.migrate_v2(self.db, self.out)
        names = {r[0] for r in self.q(self.out, "SELECT name FROM sqlite_master WHERE type='index'")}
        self.assertTrue({'mhm_measurements_history_v2', 'mhm_scalar_history_v2'} <= names)
        self.assertEqual(self.q(self.out, 'SELECT count(*) FROM scalar_history'), [(1,)])
        self.assertEqual(self.q(self.out, 'PRAGMA user_version'), [(2,)])

    def test_scalar_only_database(self):
        csv = self.root / 'h.csv'; csv.write_text(CSV); ingest_scalars(self.db, csv)
        m2.migrate_v2(self.db, self.out); self.assertEqual(self.q(self.out, 'PRAGMA user_version'), [(2,)])

    def test_history_reads_v2_and_new_ingest_after_migration_still_works(self):
        self.put('2026-11-25T12:00:00-03:00'); m2.migrate_v2(self.db, self.out)
        self.assertEqual(history(self.out, synthetic=True)[0]['timestamp'], '2026-11-25T15:00:00+00:00')
        ingest(self.out, self.wave, 'A', 'H', 4, 'mm/s', '2026-11-27T12:00:00-03:00', True)
        self.assertEqual(self.q(self.out, 'SELECT count(*) FROM measurements'), [(2,)])

    def test_refuses_existing_destination_unknown_version_and_arbitrary_db(self):
        self.put('2026-11-25T12:00:00-03:00')
        self.out.write_bytes(b'keep'); self.assertRaises(FileExistsError, m2.migrate_v2, self.db, self.out); self.assertEqual(self.out.read_bytes(), b'keep')
        self.out.unlink()
        with closing(sqlite3.connect(self.db)) as c: c.execute('PRAGMA user_version=7')
        self.assertRaises(ValueError, m2.migrate_v2, self.db, self.out)
        other = self.root / 'o.db'
        with closing(sqlite3.connect(other)) as c, c: c.execute('CREATE TABLE contatos(x)')
        self.assertRaises(ValueError, m2.migrate_v2, other, self.out); self.assertFalse(self.out.exists())
        self.assertFalse(list(self.root.glob('.mhm-*')))

    def test_already_v2_is_refused_and_backup_restore_roundtrip(self):
        self.put('2026-11-25T12:00:00-03:00'); m2.migrate_v2(self.db, self.out)
        self.assertRaises(ValueError, m2.migrate_v2, self.out, self.root / 'again.sqlite')
        restored = self.root / 'restored.sqlite'; snapshot(self.out, restored)
        self.assertEqual(self.q(restored, 'SELECT timestamp_original FROM measurements'), [('2026-11-25T12:00:00-03:00',)])
        self.assertEqual(self.q(restored, 'PRAGMA user_version'), [(2,)])

if __name__ == '__main__': unittest.main()

class IngestOnV2(Base):
    def test_v2_ingest_normalizes_dedups_and_keeps_original(self):
        self.put('2026-11-25T12:00:00-03:00'); m2.migrate_v2(self.db, self.out)
        for ts in ('2026-11-25T15:00:00Z', '2026-11-25T15:00:00+00:00'):     # same instant as the migrated row
            ingest(self.out, self.wave, 'A', 'H', 4, 'mm/s', ts, True)
        self.assertEqual(self.q(self.out, 'SELECT count(*) FROM measurements'), [(1,)])
        ingest(self.out, self.wave, 'A', 'H', 4, 'mm/s', '2026-11-28T09:00:00-03:00', True)
        self.assertEqual(self.q(self.out, 'SELECT timestamp,timestamp_original FROM measurements WHERE id=2'),
                         [('2026-11-28T12:00:00+00:00', '2026-11-28T09:00:00-03:00')])

    def test_v1_database_keeps_legacy_behaviour(self):
        self.put('2026-11-25T12:00:00-03:00')
        self.assertEqual(self.q(self.db, 'SELECT timestamp FROM measurements'), [('2026-11-25T12:00:00-03:00',)])
        self.assertNotIn('timestamp_original', [r[1] for r in self.q(self.db, 'PRAGMA table_info(measurements)')])
