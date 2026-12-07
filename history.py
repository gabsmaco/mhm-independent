"""Read-only historical views, separating units and synthetic data."""
from contextlib import closing
import sqlite3, json, csv, argparse, math
from datetime import datetime, timezone
from pathlib import Path

def utc_timestamp(value):
    dt=datetime.fromisoformat(value.replace('Z','+00:00'))
    if dt.tzinfo is None: raise ValueError('Timestamp precisa de fuso horario')
    return dt.astimezone(timezone.utc).isoformat()

def history(db, asset=None, point=None, unit=None, synthetic=False):
    sql='SELECT id,asset,point,timestamp,unit,synthetic,metrics FROM measurements WHERE synthetic=?'
    args=[int(synthetic)]
    for col,val in [('asset',asset),('point',point),('unit',unit)]:
        if val is not None: sql+=' AND '+col+'=?'; args.append(val)
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        rows=c.execute(sql,args).fetchall()
    out=[]
    for i,a,p,t,u,s,m in rows:
        out.append(dict(id=i,asset=a,point=p,timestamp=utc_timestamp(t),unit=u,synthetic=bool(s),**json.loads(m)))
    return sorted(out,key=lambda r:(r['timestamp'],r['id']))

def tree(rows):
    result={}
    for r in rows: result.setdefault(r['asset'],{}).setdefault(r['point'],set()).add(r['unit'])
    return {a:{p:sorted(u) for p,u in points.items()} for a,points in result.items()}

def trend(rows, asset, point, unit, warning=None, danger=None):
    if (warning is None)!=(danger is None): raise ValueError('Informe ambos os limites')
    if warning is not None and not (math.isfinite(warning) and math.isfinite(danger) and 0<=warning<danger): raise ValueError('Limites invalidos')
    selected=[r for r in rows if (r['asset'],r['point'],r['unit'])==(asset,point,unit)]
    if len({r['synthetic'] for r in selected})>1: raise ValueError('Nao misture dados reais e sinteticos')
    return [dict(r,alarm=('NAO_CONFIGURADO' if warning is None else 'CRITICO' if r['rms']>=danger else 'ATENCAO' if r['rms']>=warning else 'NORMAL')) for r in selected]

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--synthetic',action='store_true'); p.add_argument('--asset'); p.add_argument('--point'); p.add_argument('--unit'); p.add_argument('--warning',type=float); p.add_argument('--danger',type=float); p.add_argument('--output'); a=p.parse_args()
    rows=history(a.db,a.asset,a.point,a.unit,a.synthetic)
    if a.output:
        if not all([a.asset,a.point,a.unit]): p.error('Exportacao exige asset, point e unit')
        rows=trend(rows,a.asset,a.point,a.unit,a.warning,a.danger)
        fields=['id','asset','point','timestamp','unit','synthetic','rms','rms_ac','peak_to_peak','dominant_hz','dominant_peak','resolution_hz','alarm']
        with open(a.output,'x',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    else: print(json.dumps(tree(rows),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
