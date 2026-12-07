import sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
import calibration_store as cs, mhm
from calibration import Calibration

CAL = Calibration(sensitivity=100.0, sensor_unit='mV', eng_unit='g', origin='declarada')

class Store(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name); w = self.d / 'w.csv'; w.write_text('value\n0\n1\n0\n-1\n')
        self.db = self.d / 'a.sqlite'; self.mid = mhm.ingest(self.db, w, 'A', 'H', 4, 'g', '2026-11-25T12:00:00-03:00', True)[0]
    def count(self, t):
        with closing(sqlite3.connect(self.db)) as c: return c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]

    def test_roundtrip_is_idempotent_and_exact(self):
        fp = cs.save(self.db, CAL); self.assertEqual(cs.save(self.db, CAL), fp); self.assertEqual(self.count('calibration_records'), 1); self.assertEqual(cs.load(self.db, fp), CAL)

    def test_attach_and_lookup_and_no_silent_relink(self):
        self.assertIsNone(cs.for_measurement(self.db, self.mid)); fp = cs.attach(self.db, self.mid, CAL); self.assertEqual(cs.attach(self.db, self.mid, CAL), fp)
        self.assertEqual(cs.for_measurement(self.db, self.mid), CAL)
        with self.assertRaises(ValueError): cs.attach(self.db, self.mid, Calibration(sensitivity=50.0, sensor_unit='mV', eng_unit='g', origin='declarada'))
        self.assertEqual(cs.for_measurement(self.db, self.mid), CAL)

    def test_unknown_measurement_is_rejected_and_nothing_is_linked(self):
        with self.assertRaises(KeyError): cs.attach(self.db, 9999, CAL)
        self.assertEqual(self.count('measurement_calibration'), 0)

    def test_tampered_record_is_detected_on_load(self):
        fp = cs.save(self.db, CAL)
        with closing(sqlite3.connect(self.db)) as c, c: c.execute('UPDATE calibration_records SET record_json=replace(record_json,"100.0","1.0")')
        with self.assertRaises(ValueError): cs.load(self.db, fp)

    def test_existing_audit_and_integrity_still_pass_and_backup_carries_the_tables(self):
        import audit, backup
        cs.attach(self.db, self.mid, CAL); self.assertFalse([r for r in audit.verify(self.db) if r.get('status') in ('mismatch', 'orphan')])
        out = backup.snapshot(self.db, self.d / 'b.sqlite')
        self.assertEqual(cs.for_measurement(out, self.mid), CAL)

    def test_wrong_type_and_missing_record(self):
        with self.assertRaises(TypeError): cs.save(self.db, {'sensitivity': 1})
        cs.save(self.db, CAL)
        with self.assertRaises(KeyError): cs.load(self.db, '0' * 64)

if __name__ == '__main__': unittest.main()
