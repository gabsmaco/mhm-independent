"""Independent neutral route format; not a CSI transfer protocol."""
import argparse, csv, io, json, math, hashlib
from pathlib import Path

FIELDS = ['sequence','asset','point','unit','sample_rate_hz','samples']

def load_route(source):
    raw = Path(source).read_bytes()
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if reader.fieldnames != FIELDS:
        raise ValueError('Cabeçalho de rota neutra inválido')
    rows = []
    for line, r in enumerate(reader, 2):
        if None in r or any(v is None or not v.strip() for v in r.values()):
            raise ValueError(f'Linha {line}: campos inválidos')
        seq, n, fs = int(r['sequence']), int(r['samples']), float(r['sample_rate_hz'])
        if seq < 1 or n < 2 or not math.isfinite(fs) or fs <= 0:
            raise ValueError(f'Linha {line}: parâmetros inválidos')
        rows.append(dict(sequence=seq, asset=r['asset'].strip(), point=r['point'].strip(), unit=r['unit'].strip(), sample_rate_hz=fs, samples=n))
    rows.sort(key=lambda r:r['sequence'])
    if not rows or [r['sequence'] for r in rows] != list(range(1,len(rows)+1)):
        raise ValueError('Sequência deve ser contínua, única e iniciar em 1')
    return dict(format='mhm-neutral-route-v1', source_sha256=hashlib.sha256(raw).hexdigest(), points=rows)

def export_route(source, output):
    route = load_route(source)
    with open(output,'x',encoding='utf-8') as f:
        json.dump(route,f,ensure_ascii=False,indent=2,allow_nan=False)
    return route

if __name__ == '__main__':
    p=argparse.ArgumentParser(description='Rota neutra local; não transfere ao CSI')
    p.add_argument('source'); p.add_argument('output'); a=p.parse_args()
    print(len(export_route(a.source,a.output)['points']), 'pontos exportados')
