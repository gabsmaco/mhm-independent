"""Non-destructive migration of neutral scalar history, preserving audit evidence."""
import argparse
import os
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path
import alert_log
from backup import snapshot
from scalar_audit import COLUMNS, verify_scalars


def _migrate_scalars(source, destination):
    destination = Path(destination).absolute()
    if destination.exists():
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(prefix='.mhm-scalar-', dir=destination.parent) as folder:
        staged = Path(folder) / 'staged.sqlite'
        snapshot(source, staged, required_table='scalar_history', purpose='staging')
        with closing(sqlite3.connect(staged)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            if conn.execute('PRAGMA user_version').fetchone()[0] not in (0, 1):
                raise ValueError('Versao de esquema desconhecida')
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='measurements'").fetchone():
                raise ValueError('Banco misto: migracao separada requerida')
            columns = {r[1] for r in conn.execute('PRAGMA table_info(scalar_history)')}
            if not set(COLUMNS.split(',')) <= columns:
                raise ValueError('Esquema escalar incompativel')
            conn.execute('CREATE INDEX IF NOT EXISTS mhm_scalar_history_v1 ON scalar_history(synthetic,asset,point,unit,metric,timestamp)')
            conn.execute('PRAGMA user_version=1')
            if conn.execute('PRAGMA integrity_check').fetchall() != [('ok',)] or conn.execute('PRAGMA foreign_key_check').fetchone():
                raise ValueError('Banco inconsistente')
        if any(r['status'] in ('mismatch', 'orphan') for r in verify_scalars(staged)):
            raise ValueError('Auditoria escalar inconsistente')
        os.link(staged, destination)
    return destination


def migrate_scalars(source, destination):
    """Same as _migrate_scalars, plus one ALERT.LOG outcome event (written only after the real result; logging never changes it)."""
    started = time.perf_counter()
    try: out = _migrate_scalars(source, destination)
    except Exception as exc:
        try:
            if isinstance(exc, (FileExistsError, ValueError)): alert_log.event('MHM-5004', 'migracao recusada: ' + alert_log.sanitize_exception(exc), component='scalar_migration', exc=type(exc).__name__)
            else: alert_log.event('MHM-5003', 'migracao falhou: ' + alert_log.sanitize_exception(exc), component='scalar_migration', exc=type(exc).__name__)
        except Exception: pass
        raise
    try: alert_log.event('MHM-5001', 'migracao concluida (revisao 1)', component='scalar_migration', duration_ms=round((time.perf_counter() - started) * 1000))
    except Exception: pass
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source'); parser.add_argument('destination')
    args = parser.parse_args()
    print(migrate_scalars(args.source, args.destination))
