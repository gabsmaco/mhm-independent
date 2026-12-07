"""Consistent SQLite snapshots, without overwriting existing files.

Outcomes are written to ALERT.LOG (alert_log.py) only after the real result is known; a failing log never changes the result."""
import argparse, os, sqlite3, tempfile, time
from pathlib import Path
from contextlib import closing
import alert_log

# Tables created by MHM itself. A database must hold at least one of them, so
# arbitrary SQLite files are still refused while scalar-only databases work.
MHM_TABLES = ("measurements", "scalar_history", "neutral_routes")

# purpose -> (success code, failure code); None = internal staging copy (migrations): never logged as a backup.
PURPOSES = {'backup': ('MHM-4001', 'MHM-4002'), 'restore': ('MHM-4004', 'MHM-4005'), 'staging': None}


class BackupIntegrityError(ValueError):
    """The copy failed PRAGMA integrity_check (still a ValueError for existing callers)."""


def _integrity_ok(conn):
    return conn.execute('PRAGMA integrity_check').fetchall() == [('ok',)]


def _snapshot(source, destination, required_table):
    accepted = MHM_TABLES if required_table is None else ((required_table,) if isinstance(required_table, str) else tuple(required_table))
    if not accepted: raise ValueError('required_table vazio')
    source=Path(source).resolve(); destination=Path(destination).resolve()
    if not source.is_file(): raise FileNotFoundError(source)
    if destination.exists(): raise FileExistsError(destination)
    fd,tmp=tempfile.mkstemp(prefix='.mhm-backup-',dir=destination.parent); os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst)
            if not _integrity_ok(dst): raise BackupIntegrityError('Backup inconsistente')
            marks=','.join('?'*len(accepted))
            if not dst.execute(f"SELECT 1 FROM sqlite_master WHERE type='table' AND name IN ({marks})", accepted).fetchone(): raise ValueError('Banco sem tabela requerida')
        # Connections must close before publishing, particularly on Windows.
        os.link(tmp,destination) # atomic no-overwrite publication; requires hard-link support
    finally:
        os.unlink(tmp)
    return destination


def snapshot(source, destination, *, required_table=None, purpose='backup'):
    """required_table: None = any MHM table; str or iterable = at least one of those.
    purpose: 'backup' | 'restore' (both logged) | 'staging' (internal copy, not logged)."""
    if purpose not in PURPOSES: raise ValueError('purpose invalido')
    started = time.perf_counter()
    try:
        out = _snapshot(source, destination, required_table)
    except Exception as exc:
        if PURPOSES[purpose]: _log_failure(purpose, exc, started)
        raise
    if PURPOSES[purpose]:
        try:
            alert_log.event(PURPOSES[purpose][0], 'copia concluida e integridade verificada', component='backup', purpose=purpose,
                            size_bytes=out.stat().st_size, duration_ms=round((time.perf_counter() - started) * 1000))
            alert_log.record_resources([out.parent], component='backup', only_alerts=True)
        except Exception: pass                              # logging must never turn a good backup into a failure
    return out


def _log_failure(purpose, exc, started):
    try:
        ms = round((time.perf_counter() - started) * 1000); why = alert_log.sanitize_exception(exc)
        common = dict(component='backup', purpose=purpose, exc=type(exc).__name__, duration_ms=ms)
        if isinstance(exc, BackupIntegrityError): alert_log.event('MHM-3001', 'verificacao de integridade falhou na copia: o banco de origem pode estar danificado', **common)
        elif isinstance(exc, (FileExistsError, ValueError)): alert_log.event('MHM-4003', 'operacao recusada: ' + why, **common)
        else: alert_log.event(PURPOSES[purpose][1], 'falha na copia: ' + why, **common)
    except Exception: pass

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('destination'); a=p.parse_args(); print(snapshot(a.source,a.destination))
