"""Persist calibration records in the local SQLite database, content-addressed by fingerprint (additive, never rewrites).

Tables (created on first use; existing MHM tables are untouched):
  calibration_records(fingerprint PK, record_json, created_at)    the record exactly as declared; fingerprint re-checked on read
  measurement_calibration(measurement_id PK -> measurements.id, fingerprint -> calibration_records)   one declared calibration per measurement
A stored calibration documents what the operator DECLARED; it is not validated physically (calibration.CAL_LABEL)."""
import json, sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from calibration import Calibration

SCHEMA = ('CREATE TABLE IF NOT EXISTS calibration_records(fingerprint TEXT PRIMARY KEY CHECK(length(fingerprint)=64), record_json TEXT NOT NULL, created_at TEXT NOT NULL)',
          'CREATE TABLE IF NOT EXISTS measurement_calibration(measurement_id INTEGER PRIMARY KEY REFERENCES measurements(id), '
          'fingerprint TEXT NOT NULL REFERENCES calibration_records(fingerprint))')

def _connect(db):
    c = sqlite3.connect(Path(db).resolve(), timeout=5); c.execute('PRAGMA foreign_keys=ON'); return c

def save(db, cal):
    """Store the record (idempotent: same content -> same fingerprint, one row). Returns the fingerprint."""
    if not isinstance(cal, Calibration): raise TypeError('Calibration esperado')
    fp = cal.fingerprint(); now = datetime.now(timezone.utc).isoformat(timespec='seconds')
    with closing(_connect(db)) as c, c:
        for stmt in SCHEMA: c.execute(stmt)
        c.execute('INSERT OR IGNORE INTO calibration_records VALUES (?,?,?)', (fp, json.dumps(cal.to_dict(), sort_keys=True, ensure_ascii=False, allow_nan=False), now))
    return fp

def load(db, fingerprint):
    with closing(_connect(db)) as c:
        row = c.execute('SELECT record_json FROM calibration_records WHERE fingerprint=?', (fingerprint,)).fetchone()
    if row is None: raise KeyError('calibracao nao encontrada')
    cal = Calibration.from_dict(json.loads(row[0]))
    if cal.fingerprint() != fingerprint: raise ValueError('registro de calibracao adulterado (fingerprint nao confere)')
    return cal

def attach(db, measurement_id, cal):
    """Link one measurement to a calibration (saved if new). A measurement keeps its first link: changing it needs a new, explicit decision."""
    fp = save(db, cal)
    with closing(_connect(db)) as c, c:
        if c.execute('SELECT 1 FROM measurements WHERE id=?', (measurement_id,)).fetchone() is None: raise KeyError('medicao inexistente')
        prev = c.execute('SELECT fingerprint FROM measurement_calibration WHERE measurement_id=?', (measurement_id,)).fetchone()
        if prev and prev[0] != fp: raise ValueError('medicao ja vinculada a outra calibracao')
        c.execute('INSERT OR IGNORE INTO measurement_calibration VALUES (?,?)', (measurement_id, fp))
    return fp

def for_measurement(db, measurement_id):
    with closing(_connect(db)) as c:
        try: row = c.execute('SELECT fingerprint FROM measurement_calibration WHERE measurement_id=?', (measurement_id,)).fetchone()
        except sqlite3.OperationalError: return None            # tables never created: no calibration declared
    return load(db, row[0]) if row else None
