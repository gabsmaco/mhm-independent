"""Read-only candidate matching; never asserts that a planned collection occurred."""
import argparse, csv, io, json, math, sqlite3
from contextlib import closing
from pathlib import Path

def review(db, route_id, synthetic):
    if type(synthetic) is not bool: raise ValueError('Origem explícita obrigatória')
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        c.execute('BEGIN')
        row=c.execute('SELECT payload FROM neutral_routes WHERE id=?',(route_id,)).fetchone()
        if row is None: raise ValueError('Rota inexistente')
        tables={r[0] for r in c.execute('SELECT name FROM sqlite_master WHERE type=\'table\'')}
        result=[]
        for p in json.loads(row[0])['points']:
            key=(p['asset'],p['point'],p['unit'],int(synthetic)); matches=[]; incompatible=[]
            if 'measurements' in tables:
                for i,fs,raw in c.execute('SELECT id,fs,waveform FROM measurements WHERE asset=? AND point=? AND unit=? AND synthetic=? ORDER BY id',key):
                    n=sum(1 for _ in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
                    (matches if math.isclose(fs,p['sample_rate_hz'],rel_tol=1e-9,abs_tol=0) and n==p['samples'] else incompatible).append(i)
            scalar=0
            if 'scalar_history' in tables:
                scalar=c.execute('SELECT count(*) FROM scalar_history WHERE asset=? AND point=? AND unit=? AND synthetic=?',key).fetchone()[0]
            result.append(dict(p,compatible_waveform_ids=matches,incompatible_waveform_ids=incompatible,scalar_records=scalar))
        return dict(route_id=route_id,synthetic=synthetic,note='Candidatos históricos; não comprova execução da rota, calibração ou coleta física.',points=result)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('db'); p.add_argument('route_id',type=int); p.add_argument('--origin',choices=['synthetic','declared-real'],required=True); a=p.parse_args()
    print(json.dumps(review(a.db,a.route_id,a.origin=='synthetic'),ensure_ascii=False,indent=2))
