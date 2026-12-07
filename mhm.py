"""Independent waveform interchange prototype. No proprietary format support."""
from contextlib import closing
import argparse, csv, hashlib, io, json, math, sqlite3, sys
from pathlib import Path
import numpy as np
from history import utc_timestamp
from safe_read import MAX_INPUT_BYTES, read_limited
import alert_log

def analyze(x, fs):
    x=np.asarray(x,dtype=float)
    if x.ndim!=1 or len(x)<4 or not np.isfinite(x).all() or not math.isfinite(fs) or fs<=0: raise ValueError('Sinal ou taxa invalida')
    # Reject unrepresentable derived values rather than persist NaN/Infinity.
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            y=np.zeros_like(x) if np.all(x == x[0]) else x-x.mean(); n=len(y); a=np.abs(np.fft.rfft(y))/n; a[1:]*=2
            if n%2==0: a[-1]/=2
            f=np.fft.rfftfreq(n,1/fs); k=int(np.argmax(a[1:])+1)
            metrics={'rms':float(np.sqrt(np.mean(x*x))), 'rms_ac':float(np.sqrt(np.mean(y*y))), 'peak_to_peak':float(np.ptp(x)), 'dominant_hz':float(f[k]) if np.any(y) else None,'dominant_peak':float(a[k]),'resolution_hz':fs/n}
    except (FloatingPointError, OverflowError, ZeroDivisionError) as exc:
        alert_log.event('MHM-6001', 'resultado numerico fora da faixa suportada', component='mhm', exc=type(exc).__name__)
        raise ValueError('Sinal ou taxa fora da faixa numerica suportada') from exc
    if not np.isfinite(f).all() or not np.isfinite(a).all() or any(v is not None and not math.isfinite(v) for v in metrics.values()) or metrics['resolution_hz']<=0:
        alert_log.event('MHM-6001', 'resultado numerico invalido', component='mhm')
        raise ValueError('Resultado numerico invalido')
    return metrics,f,a

def connect(db):
    """Write connection with foreign-key enforcement (SQLite leaves it off by default)."""
    c=sqlite3.connect(db)
    try: c.execute('PRAGMA foreign_keys=ON')
    except BaseException: c.close(); raise
    return c

def ingest(db, path, asset, point, fs, unit, timestamp, synthetic=False, source_name=None):
    """Import one waveform. The outcome is logged to ALERT.LOG afterwards, without asset/point names or values."""
    try: result=_ingest(db, path, asset, point, fs, unit, timestamp, synthetic, source_name)
    except Exception as exc:
        alert_log.event('MHM-2002', 'importacao rejeitada: '+alert_log.sanitize_exception(exc), component='import', level=None if isinstance(exc,ValueError) else 'ERROR', exc=type(exc).__name__)
        raise
    alert_log.event('MHM-2001', 'medicao importada', component='import', measurement_id=result[0], unit=unit.strip(), synthetic=bool(synthetic))
    return result

def _ingest(db, path, asset, point, fs, unit, timestamp, synthetic, source_name):
    if not asset.strip() or not point.strip() or not unit.strip(): raise ValueError('Metadados obrigatorios')
    utc_timestamp(timestamp)
    raw=read_limited(path); rows=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if rows.fieldnames!=['value']: raise ValueError('CSV neutro exige coluna value')
    values=[]
    for line,r in enumerate(rows,2):
        if None in r or r['value'] is None or not r['value'].strip():
            raise ValueError(f'Linha {line}: forma de onda invalida')
        values.append(float(r['value']))
    x=np.array(values); metrics,f,a=analyze(x,fs)
    digest=hashlib.sha256(raw).hexdigest()
    with closing(connect(db)) as c, c:
        c.execute('CREATE TABLE IF NOT EXISTS measurements(id INTEGER PRIMARY KEY, asset TEXT, point TEXT, timestamp TEXT, fs REAL, unit TEXT, synthetic INTEGER, sha256 TEXT, waveform BLOB, metrics TEXT, UNIQUE(asset,point,timestamp,fs,unit,synthetic,sha256))')
        # Schema v2 (see migration_v2): store UTC so equal instants deduplicate, and keep the text as typed.
        v2='timestamp_original' in {r[1] for r in c.execute('PRAGMA table_info(measurements)')}
        original=timestamp
        if v2: timestamp=utc_timestamp(timestamp)
        c.execute('INSERT OR IGNORE INTO measurements(asset,point,timestamp,fs,unit,synthetic,sha256,waveform,metrics'+(',timestamp_original' if v2 else '')+') VALUES(?,?,?,?,?,?,?,?,?'+(',?' if v2 else '')+')',(asset,point,timestamp,fs,unit,int(synthetic),digest,raw,json.dumps(metrics,allow_nan=False))+((original,) if v2 else ()))
        id=c.execute('SELECT id FROM measurements WHERE asset=? AND point=? AND timestamp=? AND fs=? AND unit=? AND synthetic=? AND sha256=?',(asset,point,timestamp,fs,unit,int(synthetic),digest)).fetchone()[0]
        c.execute("""CREATE TABLE IF NOT EXISTS import_audit(
            event_id INTEGER PRIMARY KEY, measurement_id INTEGER NOT NULL REFERENCES measurements(id),
            imported_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            source_name TEXT NOT NULL, sha256 TEXT NOT NULL, byte_count INTEGER NOT NULL,
            synthetic INTEGER NOT NULL)""")
        c.execute('INSERT INTO import_audit(measurement_id,source_name,sha256,byte_count,synthetic) VALUES(?,?,?,?,?)',
                  (id,source_name or Path(path).name,digest,len(raw),int(synthetic)))
    return id,metrics,f,a

def main():
    alert_log.install_excepthooks('cli'); alert_log.start_session('cli')
    p=argparse.ArgumentParser(); p.add_argument('csv'); p.add_argument('--db',default='mhm.sqlite'); p.add_argument('--asset',required=True); p.add_argument('--point',required=True); p.add_argument('--fs',type=float,required=True); p.add_argument('--unit',required=True); p.add_argument('--timestamp',required=True); p.add_argument('--synthetic',action='store_true'); p.add_argument('--spectrum',default='spectrum.csv'); a=p.parse_args()
    # Never overwrite: refuse before touching the database, and create the file exclusively.
    if Path(a.spectrum).exists(): sys.exit(f'Erro: {a.spectrum} ja existe; informe --spectrum com um nome novo')
    try: i,m,f,s=ingest(a.db,a.csv,a.asset,a.point,a.fs,a.unit,a.timestamp,a.synthetic)
    except (ValueError,OSError) as exc: sys.exit(f'Erro: {exc}')
    try: out=open(a.spectrum,'x',newline='')
    except FileExistsError: sys.exit(f'Erro: {a.spectrum} foi criado durante a importacao; o banco ja recebeu a medicao {i}')
    with out:
        w=csv.writer(out); w.writerow(['frequency_hz','peak_amplitude']); w.writerows(zip(f,s))
    print(json.dumps({'id':i,'synthetic':a.synthetic,'unit':a.unit,**m},indent=2))
if __name__=='__main__': main()
