"""Opt-in, non-destructive migration of waveform databases to schema revision 1."""
import argparse
import os
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path
import alert_log
from backup import snapshot


def _migrate(source, destination):
    destination = Path(destination).absolute()
    if destination.exists():
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(prefix='.mhm-migrate-', dir=destination.parent) as folder:
        staged = Path(folder) / 'staged.sqlite'
        snapshot(source, staged, purpose='staging')
        with closing(sqlite3.connect(staged)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            version = conn.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0, 1):
                raise ValueError('Versao de esquema desconhecida')
            columns = {r[1] for r in conn.execute('PRAGMA table_info(measurements)')}
            if not {'id','asset','point','timestamp','fs','unit','synthetic','sha256','waveform','metrics'} <= columns:
                raise ValueError('Esquema de medicoes incompativel')
            conn.execute('CREATE INDEX IF NOT EXISTS mhm_measurements_history_v1 ON measurements(asset, point, timestamp)')
            conn.execute('PRAGMA user_version=1')
            if conn.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                raise ValueError('Banco inconsistente')
            if conn.execute('PRAGMA foreign_key_check').fetchone() is not None:
                raise ValueError('Referencias inconsistentes')
        os.link(staged, destination)
    return destination


def migrate(source, destination):
    """Same as _migrate, plus one ALERT.LOG outcome event (written only after the real result; logging never changes it)."""
    started = time.perf_counter()
    try: out = _migrate(source, destination)
    except Exception as exc:
        try:
            if isinstance(exc, (FileExistsError, ValueError)): alert_log.event('MHM-5004', 'migracao recusada: ' + alert_log.sanitize_exception(exc), component='migration', exc=type(exc).__name__)
            else: alert_log.event('MHM-5003', 'migracao falhou: ' + alert_log.sanitize_exception(exc), component='migration', exc=type(exc).__name__)
        except Exception: pass
        raise
    try: alert_log.event('MHM-5001', 'migracao concluida (revisao 1)', component='migration', duration_ms=round((time.perf_counter() - started) * 1000))
    except Exception: pass
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source'); parser.add_argument('destination')
    args = parser.parse_args()
    print(migrate(args.source, args.destination))
