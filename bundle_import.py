"""Explicit import of neutral scalar CSV from verified capture; no CSI decoding."""
import argparse, csv, hashlib, io, json, tempfile, zipfile
from pathlib import Path
from receive_bundle import verify
from scalar_history import FIELDS, ingest_scalars
from mhm import ingest
LIMIT=16*1024*1024

def read_member(z, entry):
    if entry['size_bytes']>LIMIT: raise ValueError('Arquivo excede limite textual')
    with z.open(entry['path']) as f: raw=f.read(LIMIT+1)
    if len(raw)!=entry['size_bytes'] or hashlib.sha256(raw).hexdigest()!=entry['sha256']:
        raise ValueError('Arquivo mudou após verificação')
    return raw

def classify(raw):
    try:
        s=raw.decode('utf-8-sig')
        if '\x00' in s: return 'unknown'
        header=next(csv.reader(io.StringIO(s)),[])
    except (UnicodeError,csv.Error): return 'unknown'
    return 'neutral_scalar_csv' if header==FIELDS else 'neutral_waveform_csv' if header==['value'] else 'unknown'

def inventory(bundle):
    with open(bundle, "rb") as stream:
        report=verify(stream)
        with zipfile.ZipFile(stream) as z:
            for e in report['files']:
                e['text_kind']=classify(read_member(z,e)) if e['kind']=='unknown' and e['size_bytes']<=LIMIT else 'not_inspected'
    return report

def import_scalar(bundle, member, db):
    with open(bundle, 'rb') as stream:
        report=verify(stream)
        e=next((e for e in report['files'] if e['path']==member),None)
        if e is None: raise ValueError('Arquivo não declarado')
        with zipfile.ZipFile(stream) as z: raw=read_member(z,e)
    if classify(raw)!='neutral_scalar_csv': raise ValueError('Formato neutro não reconhecido')
    expected='true' if report['metadata']['origin']=='synthetic' else 'false'
    for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
        if (row.get('synthetic') or '').lower()!=expected: raise ValueError('Origem divergente do pacote')
    with tempfile.TemporaryDirectory() as tmp:
        # Fixed safe filename; never extract archive paths.
        p=Path(tmp)/'neutral_scalar.csv'; p.write_bytes(raw)
        result=ingest_scalars(db,p,source_name=member)
    return dict(result,member=member,origin=report['metadata']['origin'])

def import_waveform(bundle, member, db, asset, point, fs, unit, timestamp):
    with open(bundle, 'rb') as stream:
        report=verify(stream)
        e=next((e for e in report['files'] if e['path']==member),None)
        if e is None: raise ValueError('Arquivo não declarado')
        with zipfile.ZipFile(stream) as z: raw=read_member(z,e)
    if classify(raw)!='neutral_waveform_csv': raise ValueError('Forma de onda neutra não reconhecida')
    origin=report['metadata']['origin']
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'waveform.csv'; p.write_bytes(raw)
        i,m,_,_=ingest(db,p,asset,point,float(fs),unit,timestamp,origin=='synthetic',source_name=member)
    return dict(id=i,metrics=m,member=member,origin=origin)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('bundle'); p.add_argument('--member'); p.add_argument('--db'); a=p.parse_args()
    if bool(a.member)!=bool(a.db): p.error('--member e --db devem ser usados juntos')
    print(json.dumps(import_scalar(a.bundle,a.member,a.db) if a.member else inventory(a.bundle),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
