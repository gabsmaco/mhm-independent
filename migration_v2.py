"""Opt-in, non-destructive migration to schema v2 (one user_version for the whole database).

v2 = measurements.timestamp stored as UTC ISO plus measurements.timestamp_original (as typed),
     history indexes for both tables, PRAGMA user_version=2.
The source file is never modified: the migrated copy is built in a staging folder from a consistent
snapshot and published only if every check passes. Rollback = keep using the source file.
Duplicates that appear once timestamps are normalized are REPORTED, never removed; the migration
refuses to publish until the operator resolves them.
"""
import argparse, hashlib, json, os, sqlite3, sys, tempfile
from contextlib import closing
from pathlib import Path
from backup import snapshot
from history import utc_timestamp
from scalar_audit import verify_scalars
import alert_log, time

VERSION = 2

class CollisionError(ValueError):
    def __init__(self, report):
        super().__init__(f"Migracao bloqueada: {len(report['collisions'])} colisao(oes) e {len(report['invalid'])} timestamp(s) invalido(s); nada foi publicado")
        self.report = report

def _tables(c): return {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}

def _ro(path): return sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)

def plan(source):
    """Read-only preview: what v2 would change and what blocks it."""
    rep = {'rows': 0, 'normalized': 0, 'collisions': [], 'invalid': [], 'orphans': 0, 'tables': []}
    with closing(_ro(source)) as c:
        tables = _tables(c); rep['tables'] = sorted(t for t in ('measurements', 'scalar_history', 'neutral_routes') if t in tables)
        if 'measurements' not in tables: return rep
        groups = {}
        for i, a, p, ts, fs, u, s, h in c.execute('SELECT id,asset,point,timestamp,fs,unit,synthetic,sha256 FROM measurements ORDER BY id'):
            rep['rows'] += 1
            try: norm = utc_timestamp(ts)
            except (ValueError, TypeError, AttributeError): rep['invalid'].append({'id': i, 'timestamp': ts}); continue
            if norm != ts: rep['normalized'] += 1
            groups.setdefault((a, p, norm, fs, u, s, h), []).append((i, ts))
        for key, items in groups.items():
            if len(items) > 1:
                rep['collisions'].append({'key': {'asset': key[0], 'point': key[1], 'timestamp_utc': key[2], 'fs': key[3], 'unit': key[4], 'synthetic': key[5], 'sha256': key[6]},
                                          'ids': [i for i, _ in items], 'originals': [t for _, t in items]})
        rep['orphans'] = len(c.execute('PRAGMA foreign_key_check').fetchall())
    return rep

def _digest(path):
    h = hashlib.sha256()
    with closing(_ro(path)) as c:
        if 'measurements' in _tables(c):
            for row in c.execute('SELECT id,asset,point,fs,unit,synthetic,sha256,waveform,metrics FROM measurements ORDER BY id'): h.update(repr(row).encode())
        if 'import_audit' in _tables(c):
            for row in c.execute('SELECT * FROM import_audit ORDER BY event_id'): h.update(repr(row).encode())
    return h.hexdigest()

def _migrate_v2(source, destination):
    destination = Path(destination).absolute()
    if destination.exists(): raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(prefix='.mhm-migrate-v2-', dir=destination.parent) as folder:
        staged = Path(folder) / 'staged.sqlite'
        snapshot(source, staged, purpose='staging')    # any MHM table required; consistent copy
        with closing(_ro(staged)) as c: version = c.execute('PRAGMA user_version').fetchone()[0]
        if version == VERSION: raise ValueError('Banco ja esta na versao 2')
        if version not in (0, 1): raise ValueError('Versao de esquema desconhecida')
        rep = plan(staged)
        if rep['collisions'] or rep['invalid']: raise CollisionError(rep)
        before_payload = _digest(staged); before_scalar = [r['status'] for r in verify_scalars(staged)]
        with closing(sqlite3.connect(staged)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE'); tables = _tables(conn)
            if 'measurements' in tables:
                cols = {r[1] for r in conn.execute('PRAGMA table_info(measurements)')}
                if not {'id', 'asset', 'point', 'timestamp', 'fs', 'unit', 'synthetic', 'sha256', 'waveform', 'metrics'} <= cols: raise ValueError('Esquema de medicoes incompativel')
                conn.execute('ALTER TABLE measurements ADD COLUMN timestamp_original TEXT')
                for i, ts in conn.execute('SELECT id,timestamp FROM measurements').fetchall():
                    conn.execute('UPDATE measurements SET timestamp_original=?, timestamp=? WHERE id=?', (ts, utc_timestamp(ts), i))
                conn.execute('CREATE INDEX IF NOT EXISTS mhm_measurements_history_v2 ON measurements(asset, point, timestamp)')
            if 'scalar_history' in tables:
                conn.execute('CREATE INDEX IF NOT EXISTS mhm_scalar_history_v2 ON scalar_history(synthetic, asset, point, unit, metric, timestamp)')
            conn.execute(f'PRAGMA user_version={VERSION}')
            if conn.execute('PRAGMA integrity_check').fetchall() != [('ok',)]: raise ValueError('Banco inconsistente')
        if _digest(staged) != before_payload: raise ValueError('Conteudo alterado pela migracao')
        if [r['status'] for r in verify_scalars(staged)] != before_scalar: raise ValueError('Auditoria escalar alterada pela migracao')
        os.link(staged, destination)
    return rep

def migrate_v2(source, destination):
    """Outcome goes to ALERT.LOG after the fact (never before): ok / blocked by collisions / refused / failed."""
    started = time.perf_counter()
    try: rep = _migrate_v2(source, destination)
    except CollisionError as exc:
        alert_log.event('MHM-5002', 'migracao v2 bloqueada: colisoes ou timestamps invalidos; nada foi publicado', component='migration_v2', rows=exc.report['rows'],
                        collisions=len(exc.report['collisions']), invalid=len(exc.report['invalid'])); raise
    except (FileExistsError, ValueError) as exc:
        alert_log.event('MHM-5004', 'migracao v2 recusada: ' + alert_log.sanitize_exception(exc), component='migration_v2', exc=type(exc).__name__); raise
    except Exception as exc:
        alert_log.event('MHM-5003', 'migracao v2 falhou: ' + alert_log.sanitize_exception(exc), component='migration_v2', exc=type(exc).__name__); raise
    alert_log.event('MHM-5001', 'migracao v2 concluida; origem intacta', component='migration_v2', rows=rep['rows'], normalized=rep['normalized'], orphans=rep['orphans'],
                    duration_ms=round((time.perf_counter() - started) * 1000))
    return rep

def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0]); p.add_argument('source'); p.add_argument('destination', nargs='?')
    p.add_argument('--plan', action='store_true', help='somente relatorio, sem criar arquivo'); a = p.parse_args()
    try:
        if a.plan or not a.destination:
            rep = plan(a.source); print(json.dumps(rep, indent=2, ensure_ascii=False)); sys.exit(2 if rep['collisions'] or rep['invalid'] else 0)
        print(json.dumps(migrate_v2(a.source, a.destination), indent=2, ensure_ascii=False))
    except CollisionError as exc:
        print(json.dumps(exc.report, indent=2, ensure_ascii=False)); sys.exit(f'Erro: {exc}')
    except (ValueError, OSError, sqlite3.Error) as exc: sys.exit(f'Erro: {exc}')

if __name__ == '__main__': main()
