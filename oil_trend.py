"""Independent neutral oil-analysis trend reader. No vendor format or automatic diagnosis."""
import argparse
import csv
import io
import json
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from history import utc_timestamp

FIELDS = ['asset', 'point', 'timestamp', 'analyte', 'unit', 'value', 'synthetic']
MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 50000


def read_samples(path):
    with Path(path).open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Arquivo excede o limite de leitura')
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')), strict=True)
    if reader.fieldnames != FIELDS:
        raise ValueError('Cabecalho de oleo invalido')
    groups = defaultdict(list)
    seen = set()
    for i, row in enumerate(reader, 1):
        if i > MAX_ROWS or None in row or any(v is None or not v.strip() for v in row.values()):
            raise ValueError('Registro invalido ou limite excedido')
        row = {k: v.strip() for k, v in row.items()}
        value = float(row['value'])
        if not math.isfinite(value) or value < 0 or row['synthetic'].lower() not in ('true', 'false'):
            raise ValueError('Valor ou origem invalida')
        key = (row['asset'], row['point'], row['analyte'], row['unit'], row['synthetic'].lower() == 'true')
        date = utc_timestamp(row['timestamp'])
        identity = (key, date)
        if identity in seen:
            raise ValueError('Amostra duplicada na mesma serie')
        seen.add(identity)
        groups[key].append((date, value))
    if not groups:
        raise ValueError('Arquivo sem amostras')
    return {key: sorted(rows) for key, rows in groups.items()}


def summarize(groups, *, synthetic, limits=None):
    """Limits keyed by (analyte, unit), supplied by operator; never inferred."""
    if type(synthetic) is not bool:
        raise ValueError('Origem deve ser explicitamente selecionada')
    limits = {} if limits is None else limits
    for low, high in limits.values():
        if not all(math.isfinite(x) and x >= 0 for x in (low, high)) or low > high:
            raise ValueError('Limites invalidos')
    results = []
    for key, samples in sorted(groups.items()):
        asset, point, analyte, unit, origin = key
        if origin != synthetic:
            continue
        first_date, first_value = samples[0]
        last_date, last_value = samples[-1]
        days = (datetime.fromisoformat(last_date) - datetime.fromisoformat(first_date)).total_seconds() / 86400
        delta = last_value - first_value
        rate = delta / days if days else None
        if rate is not None and not math.isfinite(rate):
            raise ValueError('Taxa fora da faixa numerica')
        bounds = limits.get((analyte, unit))
        status = 'no_limit' if bounds is None else ('outside_limit' if not bounds[0] <= last_value <= bounds[1] else 'within_limit')
        results.append(dict(asset=asset, point=point, analyte=analyte, unit=unit, synthetic=origin,
                            samples=len(samples), first_timestamp=first_date, last_timestamp=last_date,
                            first_value=first_value, last_value=last_value, delta=delta, change_per_day=rate,
                            min_value=min(v for _, v in samples), max_value=max(v for _, v in samples),
                            status=status, limits=list(bounds) if bounds is not None else None))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('--origin', choices=('synthetic', 'declared-real'), required=True)
    parser.add_argument('--limit', nargs=4, action='append', default=[], metavar=('ANALYTE','UNIT','LOW','HIGH'))
    args = parser.parse_args()
    limits = {(a, u): (float(lo), float(hi)) for a, u, lo, hi in args.limit}
    if len(limits) != len(args.limit):
        parser.error('Limite duplicado')
    print(json.dumps(summarize(read_samples(args.source), synthetic=args.origin == 'synthetic', limits=limits), ensure_ascii=False, indent=2, allow_nan=False))

if __name__ == '__main__':
    main()
