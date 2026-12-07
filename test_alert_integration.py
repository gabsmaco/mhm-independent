"""ALERT.LOG wired into backup, migration, import, audit and calculation: logged after the real result, no sensitive data,
and a failing log never changes what the operation does."""
import json, os, sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import numpy as np
import alert_log, backup, migration_v2 as m2
from app_core import import_measurement, import_batch, export_audit
from mhm import ingest, analyze
from scalar_history import ingest_scalars

SECRET_ASSET = 'CLIENTE-ACME-CONFIDENCIAL'
SECRET_VALUE = 'SEGREDO987'

class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root = Path(t.name); self.logs = self.root / 'logs'
        p = patch.dict(os.environ, {'MHM_LOG_DIR': str(self.logs)}); p.start(); self.addCleanup(p.stop); alert_log.reset(); self.addCleanup(alert_log.reset)
        self.db = self.root / 'src.sqlite'; self.wave = self.root / 'w.csv'; self.wave.write_text('value\n0\n1\n0\n-1\n')
    def put(self, ts='2026-11-25T12:00:00-03:00', asset=SECRET_ASSET):
        return ingest(self.db, self.wave, asset, 'PONTO-H', 4, 'mm/s', ts, True)[0]
    def recs(self, code=None):
        f = self.logs / 'alert.log'
        rs = [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []
        return [r for r in rs if code is None or r['code'] == code]
    def raw(self): f = self.logs / 'alert.log'; return f.read_text() if f.exists() else ''
    def assertClean(self):
        raw = self.raw()
        for leak in (str(self.root), SECRET_ASSET, 'PONTO-H', SECRET_VALUE): self.assertNotIn(leak, raw)

class BackupLogging(Base):
    def test_success_is_logged_after_publication_with_size_and_no_paths(self):
        self.put(); out = self.root / 'b.sqlite'; backup.snapshot(self.db, out)
        (r,) = self.recs('MHM-4001'); self.assertEqual((r['level'], r['component']), ('INFO', 'backup'))
        self.assertEqual(r['f']['size_bytes'], out.stat().st_size); self.assertIn('duration_ms', r['f']); self.assertEqual(r['f']['purpose'], 'backup'); self.assertClean()

    def test_publication_failure_logs_error_and_never_success(self):
        self.put(); out = self.root / 'b.sqlite'
        with patch('backup.os.link', side_effect=OSError('simulated publication failure')), self.assertRaises(OSError): backup.snapshot(self.db, out)
        self.assertEqual(self.recs('MHM-4001'), []); (r,) = self.recs('MHM-4002'); self.assertEqual((r['level'], r['f']['exc']), ('ERROR', 'OSError')); self.assertFalse(out.exists())

    def test_refusals_are_warnings_not_errors(self):
        self.put(); out = self.root / 'b.sqlite'; out.write_bytes(b'keep')
        with self.assertRaises(FileExistsError): backup.snapshot(self.db, out)
        other = self.root / 'o.db'
        with closing(sqlite3.connect(other)) as c, c: c.execute('CREATE TABLE contatos(x)')
        with self.assertRaises(ValueError): backup.snapshot(other, self.root / 'o2.sqlite')
        rs = self.recs('MHM-4003'); self.assertEqual(len(rs), 2); self.assertEqual({r['level'] for r in rs}, {'WARNING'}); self.assertEqual(self.recs('MHM-4002'), [])

    def test_not_a_database_is_an_error(self):
        bad = self.root / 'bad'; bad.write_bytes(b'invalid'); 
        with self.assertRaises(sqlite3.DatabaseError): backup.snapshot(bad, self.root / 'o.sqlite')
        (r,) = self.recs('MHM-4002'); self.assertEqual(r['f']['exc'], 'DatabaseError')

    def test_failed_integrity_check_is_critical_and_nothing_is_published(self):
        self.put(); out = self.root / 'b.sqlite'
        with patch('backup._integrity_ok', return_value=False), self.assertRaises(ValueError): backup.snapshot(self.db, out)
        (r,) = self.recs('MHM-3001'); self.assertEqual((r['level'], r['component']), ('CRITICAL', 'backup')); self.assertFalse(out.exists()); self.assertEqual(self.recs('MHM-4001'), [])

    def test_restore_and_staging_purposes(self):
        self.put(); b = self.root / 'b.sqlite'; backup.snapshot(self.db, b); backup.snapshot(b, self.root / 'r.sqlite', purpose='restore'); backup.snapshot(b, self.root / 's.sqlite', purpose='staging')
        self.assertEqual([r['code'] for r in self.recs() if r['code'].startswith('MHM-4')], ['MHM-4001', 'MHM-4004'])   # staging copies are internal: no event
        with self.assertRaises(ValueError): backup.snapshot(b, self.root / 'x.sqlite', purpose='inventado')

    def test_a_broken_log_never_changes_the_backup(self):
        self.put(); out = self.root / 'b.sqlite'
        with patch.object(alert_log.AlertLog, '_append', side_effect=OSError('disco cheio')): backup.snapshot(self.db, out)
        with closing(sqlite3.connect(out)) as c: self.assertEqual(c.execute('select count(*) from measurements').fetchone()[0], 1)

    def test_low_free_space_is_reported_as_warning(self):
        self.put(); out = self.root / 'b.sqlite'
        usage = type('U', (), {'total': 100 * 2**30, 'used': 98 * 2**30, 'free': 2 * 2**30})()
        with patch('alert_log.shutil.disk_usage', return_value=usage): backup.snapshot(self.db, out)
        codes = [r['code'] for r in self.recs()]; self.assertIn('MHM-4001', codes); self.assertIn('MHM-8002', codes)

class MigrationLogging(Base):
    def test_ok_blocked_and_rejected(self):
        self.put(); m2.migrate_v2(self.db, self.root / 'v2.sqlite')
        (ok,) = self.recs('MHM-5001'); self.assertEqual(ok['f']['rows'], 1); self.assertEqual(ok['f']['normalized'], 1); self.assertEqual(self.recs('MHM-4001'), [])   # staging is not a backup
        for ts in ('2026-11-26T12:00:00-03:00', '2026-11-26T15:00:00Z'): self.put(ts)
        with self.assertRaises(m2.CollisionError): m2.migrate_v2(self.db, self.root / 'v3.sqlite')
        (bl,) = self.recs('MHM-5002'); self.assertEqual((bl['level'], bl['f']['collisions']), ('WARNING', 1)); self.assertEqual(len(self.recs('MHM-5001')), 1)
        with self.assertRaises(FileExistsError): m2.migrate_v2(self.db, self.root / 'v2.sqlite')
        with self.assertRaises(ValueError): m2.migrate_v2(self.root / 'v2.sqlite', self.root / 'v4.sqlite')
        self.assertEqual(len(self.recs('MHM-5004')), 2); self.assertClean()

    def test_unexpected_failure_is_an_error(self):
        self.put()
        with patch('migration_v2._digest', side_effect=RuntimeError('boom')), self.assertRaises(RuntimeError): m2.migrate_v2(self.db, self.root / 'v2.sqlite')
        (r,) = self.recs('MHM-5003'); self.assertEqual((r['level'], r['f']['exc']), ('ERROR', 'RuntimeError')); self.assertEqual(self.recs('MHM-5001'), [])

class ImportLogging(Base):
    def test_import_ok_logs_id_unit_and_no_names(self):
        i = import_measurement(self.db, self.wave, SECRET_ASSET, 'PONTO-H', '4', 'mm/s', '2026-11-25T12:00:00-03:00', True)[0]
        (r,) = self.recs('MHM-2001'); self.assertEqual((r['f']['measurement_id'], r['f']['unit'], r['f']['synthetic']), (i, 'mm/s', True)); self.assertClean()

    def test_rejected_input_never_echoes_the_offending_value(self):
        bad = self.root / 'bad.csv'; bad.write_text(f'value\n1\n{SECRET_VALUE}\n3\n4\n')
        with self.assertRaises(ValueError): import_measurement(self.db, bad, SECRET_ASSET, 'PONTO-H', '4', 'mm/s', '2026-11-25T12:00:00-03:00', True)
        (r,) = self.recs('MHM-2002'); self.assertEqual((r['level'], r['f']['exc']), ('WARNING', 'ValueError')); self.assertClean()
        with self.assertRaises(ValueError): import_measurement(self.db, self.wave, SECRET_ASSET, 'PONTO-H', 'nan', 'mm/s', '2026-11-25T12:00:00-03:00', True)
        self.assertEqual(len(self.recs('MHM-2002')), 2); self.assertEqual(self.recs('MHM-2001'), [])

    def test_batch_summary_counts_and_level(self):
        man = self.root / 'm.csv'; man.write_text(f'file,asset,point,fs,unit,timestamp,synthetic\nw.csv,{SECRET_ASSET},PONTO-H,4,mm/s,2026-11-25T12:00:00-03:00,true\nnao-existe.csv,{SECRET_ASSET},PONTO-H,4,mm/s,2026-11-26T12:00:00-03:00,true\n')
        self.assertEqual(import_batch(self.db, man, self.root / 'rep.json'), (1, 1))
        (r,) = self.recs('MHM-2003'); self.assertEqual((r['level'], r['f']['ok'], r['f']['errors']), ('WARNING', 1, 1)); self.assertClean()

    def test_clean_batch_is_info(self):
        man = self.root / 'm.csv'; man.write_text(f'file,asset,point,fs,unit,timestamp,synthetic\nw.csv,A,H,4,mm/s,2026-11-25T12:00:00-03:00,true\n')
        import_batch(self.db, man, self.root / 'rep.json'); self.assertEqual(self.recs('MHM-2003')[0]['level'], 'INFO')

class AuditAndCalc(Base):
    def test_audit_ok_and_mismatch(self):
        self.put(); export_audit(self.db, self.root / 'a1.json'); self.assertEqual(self.recs('MHM-3003')[0]['f']['ok'], 1); self.assertEqual(self.recs('MHM-3002'), [])
        with closing(sqlite3.connect(self.db)) as c, c: c.execute("UPDATE measurements SET waveform=? WHERE id=1", (b'value\n9\n9\n9\n9\n',))
        export_audit(self.db, self.root / 'a2.json'); (r,) = self.recs('MHM-3002'); self.assertEqual((r['level'], r['f']['mismatch']), ('ERROR', 1)); self.assertClean()

    def test_unrepresentable_signal_is_a_calc_warning(self):
        with self.assertRaises(ValueError): analyze(np.array([1e308, -1e308, 1e308, -1e308]), 1000.0)
        (r,) = self.recs('MHM-6001'); self.assertEqual((r['level'], r['component']), ('WARNING', 'mhm')); self.assertNotIn('1e+308', self.raw())

if __name__ == '__main__': unittest.main()


class LegacyMigrationLogging(unittest.TestCase):
    def setUp(self):
        import alert_log as al, tempfile as tf
        self.al = al; t = tf.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name); self.log = self.d / 'a.log'; al.configure(self.log); self.addCleanup(al.reset)
    def codes(self): return [json.loads(l)['code'] for l in self.log.read_text().splitlines()] if self.log.exists() else []

    def test_waveform_migration_logs_ok_and_refusal_but_not_the_staging_copy(self):
        import mhm, migration
        w = self.d / 'w.csv'; w.write_text('value\n0\n1\n0\n-1\n'); db = self.d / 'a.sqlite'
        mhm.ingest(db, w, 'A', 'H', 4, 'mm/s', '2026-11-25T12:00:00-03:00', True); before = self.codes().count('MHM-4001')
        migration.migrate(db, self.d / 'b.sqlite'); self.assertIn('MHM-5001', self.codes()); self.assertEqual(self.codes().count('MHM-4001'), before)
        with self.assertRaises(FileExistsError): migration.migrate(db, self.d / 'b.sqlite')
        self.assertEqual(self.codes()[-1], 'MHM-5004')

    def test_failed_migration_is_not_reported_as_ok(self):
        import migration
        with self.assertRaises(FileNotFoundError): migration.migrate(self.d / 'nope.sqlite', self.d / 'c.sqlite')
        self.assertEqual(self.codes(), ['MHM-5003'])


class BundleRejectionLogging(unittest.TestCase):
    def test_bad_bundle_is_logged_once_without_its_path_and_still_raises(self):
        import alert_log as al, receive_bundle
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / 'a.log'; al.configure(log); self.addCleanup(al.reset); bad = Path(d) / 'segredo-cliente.zip'; bad.write_bytes(b'not a zip')
            with self.assertRaises(Exception): receive_bundle.verify(bad)
            recs = [json.loads(l) for l in log.read_text().splitlines()]
            self.assertEqual([r['code'] for r in recs], ['MHM-2002']); self.assertNotIn('segredo-cliente', log.read_text())


class DiagnosticsLogging(unittest.TestCase):
    def test_integrity_error_is_logged_critical_and_ok_database_is_silent(self):
        import alert_log as al, diagnostics, mhm
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); log = d / 'a.log'; al.configure(log); self.addCleanup(al.reset)
            w = d / 'w.csv'; w.write_text('value\n0\n1\n0\n-1\n'); db = d / 'a.sqlite'; mhm.ingest(db, w, 'A', 'H', 4, 'mm/s', '2026-11-25T12:00:00-03:00', True)
            n = len(log.read_text().splitlines()); self.assertEqual(diagnostics.collect(db)['database']['status'], 'ok'); self.assertEqual(len(log.read_text().splitlines()), n)
            with patch('diagnostics.sqlite3.connect') as con:
                con.return_value.execute.return_value.fetchone.return_value = ('*** in database main ***',)
                con.return_value.execute.return_value.fetchall.return_value = []
                self.assertEqual(diagnostics.collect(db)['database']['status'], 'integrity_error')
            last = json.loads(log.read_text().splitlines()[-1]); self.assertEqual((last['code'], last['level']), ('MHM-3001', 'CRITICAL'))
