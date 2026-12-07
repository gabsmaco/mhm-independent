"""Deterministic SYNTHETIC demonstration database (not field data; no instrument or model implied).

Three assets, two points each, one daily measurement per point. One bearing point degrades over the period
(rising 1x/2x and a repetitive-impact component), the others stay healthy. Everything is imported through the
public mhm.ingest / scalar_history paths with synthetic=True, so it carries the normal import audit.
"""
import argparse, json, os, sys, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
from mhm import ingest, analyze
from scalar_history import ingest_scalars

SEED = 20261225
FS = 5120.0
RPM = 1800.0
UNIT = 'mm/s'
LIMITS = {'warning': 3.0, 'danger': 5.0, 'unit': UNIT, 'source': 'operador (demonstracao)'}
POINTS = [('BOMBA-01', 'MOT-LA'), ('BOMBA-01', 'MOT-LOA'), ('BOMBA-02', 'MOT-LA'), ('BOMBA-02', 'MOT-LOA'), ('VENT-01', 'ROL-A'), ('VENT-01', 'ROL-B')]
FAULT_POINT = ('BOMBA-02', 'MOT-LOA')
HEALTHY_POINT = ('BOMBA-01', 'MOT-LA')
BPFO_ORDERS = 3.58   # illustrative ratio only, not a real bearing

def _signal(rng, n, base, fault):
    t = np.arange(n) / FS; f1 = RPM / 60.0
    x = base * np.sin(2 * np.pi * f1 * t + rng.uniform(0, 2 * np.pi)) + 0.35 * base * np.sin(2 * np.pi * 2 * f1 * t + rng.uniform(0, 2 * np.pi))
    x += rng.normal(0, 0.12, n)
    if fault > 0:                                   # repetitive impacts at BPFO, ringing at ~1.2 kHz
        period = int(round(FS / (BPFO_ORDERS * f1))); ring = np.exp(-np.arange(80) / 15.0) * np.sin(2 * np.pi * 1200 * np.arange(80) / FS)
        for k in range(0, n - 80, period): x[k:k + 80] += fault * ring
    return x

def build(destination, *, days=20, samples=4096, seed=SEED, start=datetime(2026, 11, 1, 12, 0, tzinfo=timezone(timedelta(hours=-3)))):
    if not isinstance(days, int) or not 1 <= days <= 120: raise ValueError('days entre 1 e 120')
    if not isinstance(samples, int) or samples < 256 or samples > 65536 or samples & (samples - 1): raise ValueError('samples: potencia de 2 entre 256 e 65536')
    destination = Path(destination).absolute()
    if destination.exists(): raise FileExistsError(destination)
    rng = np.random.default_rng(seed); count = 0; scalar_lines = ['asset,point,timestamp,unit,metric,value,synthetic']
    with tempfile.TemporaryDirectory(prefix='.mhm-demo-', dir=destination.parent) as folder:
        work = Path(folder); staged = work / 'demo.sqlite'
        for d in range(days):
            ts = (start + timedelta(days=d)).isoformat(); progress = d / max(days - 1, 1)
            for asset, point in POINTS:
                faulty = (asset, point) == FAULT_POINT
                base = 1.4 + 0.1 * rng.standard_normal() + (7.5 * progress ** 1.5 if faulty else 0.0)
                x = _signal(rng, samples, base, fault=(2.2 * progress ** 1.5) if faulty else 0.0)
                f = work / f'{asset}_{point}_{d}.csv'; f.write_text('value\n' + '\n'.join(repr(float(v)) for v in x) + '\n')
                ingest(staged, f, asset, point, FS, UNIT, ts, True, source_name=f.name); count += 1
                m, _, _ = analyze(x, FS); scalar_lines.append(f"{asset},{point},{ts},{UNIT},rms,{m['rms']:.6g},true")
        sc = work / 'escalares_demo.csv'; sc.write_text('\n'.join(scalar_lines) + '\n'); res = ingest_scalars(staged, sc, source_name=sc.name)
        os.link(staged, destination)               # publish without overwriting; fails cleanly if it appeared meanwhile
    return {'measurements': count, 'scalars': res['inserted'], 'seed': seed, 'synthetic': True, 'limits': LIMITS, 'fault_point': list(FAULT_POINT)}

def main():
    p = argparse.ArgumentParser(description='Gera o banco de DEMONSTRACAO sintetico'); p.add_argument('destination')
    p.add_argument('--days', type=int, default=20); p.add_argument('--samples', type=int, default=4096); a = p.parse_args()
    try: print(json.dumps(build(a.destination, days=a.days, samples=a.samples), indent=2, ensure_ascii=False))
    except (ValueError, OSError) as exc: sys.exit(f'Erro: {exc}')

if __name__ == '__main__': main()
