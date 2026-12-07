"""Importação de manifesto neutro, não um decodificador CSI."""
import argparse, csv, json
from pathlib import Path
from mhm import ingest
FIELDS=['file','asset','point','fs','unit','timestamp','synthetic']
def run(db, manifest):
    manifest=Path(manifest).resolve(); root=manifest.parent
    with manifest.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=FIELDS: raise ValueError('Cabeçalho inválido: '+','.join(FIELDS))
        rows=list(reader)
    results=[]
    for line,r in enumerate(rows,2):
        try:
            if None in r or any(v is None or not v.strip() for v in r.values()): raise ValueError('Campos inválidos')
            p=(root/r['file']).resolve()
            if Path(r['file']).is_absolute() or not p.is_relative_to(root): raise ValueError('Arquivo fora da pasta do manifesto')
            if r['synthetic'] not in ('true','false'): raise ValueError('synthetic exige true ou false')
            i,m,_,_=ingest(db,p,r['asset'],r['point'],float(r['fs']),r['unit'],r['timestamp'],r['synthetic']=='true')
            results.append(dict(line=line,status='ok',id=i,metrics=m))
        except Exception as e: results.append(dict(line=line,status='error',error=str(e)))
    return results

def main():
    p=argparse.ArgumentParser(); p.add_argument('manifest'); p.add_argument('--db',required=True); a=p.parse_args()
    results=run(a.db,a.manifest); print(json.dumps(results,ensure_ascii=False,indent=2)); return int(any(r['status']=='error' for r in results))
if __name__=='__main__': raise SystemExit(main())
