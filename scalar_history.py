"""Neutral scalar history; deliberately separate from waveform-derived metrics."""
import argparse, csv, hashlib, io, json, math, sqlite3
from contextlib import closing
from pathlib import Path
from history import utc_timestamp
from safe_read import read_limited
from scalar_audit import fingerprint

FIELDS=['asset','point','timestamp','unit','metric','value','synthetic']
METRICS={'rms','peak','peak_to_peak','overall_unspecified'}

def ingest_scalars(db, source, *, source_name=None):
    raw=read_limited(source); digest=hashlib.sha256(raw).hexdigest()
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if reader.fieldnames!=FIELDS: raise ValueError('Cabecalho neutro invalido')
    rows=[]
    for line,r in enumerate(reader,2):
        if None in r or any(v is None or not v.strip() for v in r.values()): raise ValueError(f'Linha {line}: campos invalidos')
        v=float(r['value']); s=r['synthetic'].lower()
        if not math.isfinite(v) or v<0 or s not in ('true','false') or r['metric'] not in METRICS: raise ValueError(f'Linha {line}: valor, origem ou metrica invalida')
        rows.append((r['asset'],r['point'],utc_timestamp(r['timestamp']),r['unit'],r['metric'],v,int(s=='true'),digest,line,(Path(source).name if source_name is None else source_name)))
    if not rows: raise ValueError('Arquivo vazio')
    with closing(sqlite3.connect(db)) as c, c:
        c.execute('''CREATE TABLE IF NOT EXISTS scalar_history(asset TEXT,point TEXT,timestamp TEXT,unit TEXT,metric TEXT,value REAL,synthetic INTEGER,sha256 TEXT,source_line INTEGER,source_name TEXT, UNIQUE(sha256,source_line))''')
        c.execute('CREATE TABLE IF NOT EXISTS scalar_audit(sha256 TEXT,source_line INTEGER,fingerprint TEXT NOT NULL,PRIMARY KEY(sha256,source_line))')
        inserted=0
        for row in rows:
            cur=c.execute('INSERT OR IGNORE INTO scalar_history VALUES(?,?,?,?,?,?,?,?,?,?)',row)
            if cur.rowcount:
                c.execute('INSERT INTO scalar_audit VALUES(?,?,?)',(row[7],row[8],fingerprint(row)))
                inserted+=1
        return {'accepted':len(rows),'inserted':inserted,'sha256':digest}


def read_scalars(db, synthetic, asset=None, point=None, unit=None, metric=None):
    sql='SELECT * FROM scalar_history WHERE synthetic=?'; args=[int(synthetic)]
    for col,val in [('asset',asset),('point',point),('unit',unit),('metric',metric)]:
        if val is not None: sql+=' AND '+col+'=?'; args.append(val)
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        c.row_factory=sqlite3.Row
        return [dict(r) for r in c.execute(sql+' ORDER BY timestamp,sha256,source_line',args)]

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); sub=p.add_subparsers(dest='action',required=True)
    i=sub.add_parser('import'); i.add_argument('source'); q=sub.add_parser('list'); q.add_argument('--synthetic',action='store_true')
    for name in ('asset','point','unit','metric'): q.add_argument('--'+name)
    a=p.parse_args(); result=ingest_scalars(a.db,a.source) if a.action=='import' else read_scalars(a.db,a.synthetic,a.asset,a.point,a.unit,a.metric)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
