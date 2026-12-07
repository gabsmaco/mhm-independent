"""Privacy-first local support report; no raw data, paths or exception messages."""
import json, platform, sqlite3, sys, zipfile
from contextlib import closing
from pathlib import Path
import alert_log

VERSION = '0.80.0'
TABLES = ('measurements', 'import_audit', 'scalar_history', 'scalar_audit', 'routes', 'route_points')

def collect(db):
    report = {'format': 1, 'version': VERSION, 'system': platform.system(),
              'python': '.'.join(map(str, sys.version_info[:3])), 'sqlite': sqlite3.sqlite_version,
              'database': {'status': 'unavailable'}}
    try:
        with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro', uri=True, timeout=2)) as c:
            c.execute('PRAGMA query_only=ON')
            c.execute('BEGIN')
            tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            ok = c.execute('PRAGMA quick_check(1)').fetchone() == ('ok',)
            report['database'] = {'status': 'ok' if ok else 'integrity_error',
                                  'recognized_tables': [t for t in TABLES if t in tables]}
    except (sqlite3.Error, OSError, ValueError):
        pass
    if report['database']['status'] == 'integrity_error':       # a real finding: record it (no path; logging never changes the report)
        try: alert_log.event('MHM-3001', 'quick_check falhou ao gerar diagnostico: o banco pode estar danificado', component='diagnostics')
        except Exception: pass
    return report

def export(db, output):
    report = collect(db)
    # Exclusive creation; remove incomplete file only if we created it.
    output = Path(output)
    with output.open('xb') as stream:
        try:
            with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr('diagnostico.json', json.dumps(report, indent=2))
        except BaseException:
            stream.close()
            output.unlink()
            raise
    return report

if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('db'); p.add_argument('output'); a=p.parse_args()
    print(json.dumps(export(a.db,a.output),indent=2))
