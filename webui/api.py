"""Read-only JSON-ready queries for the local web UI. No Tk, no writes, bounded payloads.
Every payload states origin (synthetic / declared-real), unit and, for spectra, window and convention."""
import csv, io, math, sqlite3
from contextlib import closing
from pathlib import Path
import numpy as np
from history import history, trend as _trend
from spectrum_lab import spectrum as _spectrum, amplitude_label, SCALLOPING_NOTE, WINDOW_NAMES

MAX_POINTS = 5000
MIN_POINTS = 16

def _origin(synthetic): return 'synthetic' if synthetic else 'declared-real'

def _ro(db):
    p = Path(db)
    if not p.is_file(): raise ValueError('Banco nao encontrado')
    return sqlite3.connect(p.resolve().as_uri() + '?mode=ro', uri=True)

def _points(n):
    if isinstance(n, bool) or not isinstance(n, int) or not MIN_POINTS <= n <= MAX_POINTS: raise ValueError(f'max_points entre {MIN_POINTS} e {MAX_POINTS}')
    return n

def _num(v, name):
    if v is None: return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v): raise ValueError(f'{name} invalido')
    return float(v)

def _rows(db, synthetic):
    try: return history(db, synthetic=bool(synthetic))
    except (sqlite3.Error, OSError) as exc: raise ValueError('Banco sem tabela de medicoes ou ilegivel') from exc

def tree(db, synthetic):
    groups = {}
    for r in _rows(db, synthetic): groups.setdefault((r['asset'], r['point'], r['unit']), []).append(r)
    items = [{'asset': a, 'point': p, 'unit': u, 'count': len(v), 'first': v[0]['timestamp'], 'last': v[-1]['timestamp'], 'last_rms': v[-1]['rms']}
             for (a, p, u), v in sorted(groups.items())]
    return {'origin': _origin(synthetic), 'items': items}

def trend(db, asset, point, unit, synthetic, warning=None, danger=None):
    warning, danger = _num(warning, 'warning'), _num(danger, 'danger')
    try: rows = _trend(_rows(db, synthetic), asset, point, unit, warning, danger)
    except (TypeError, KeyError) as exc: raise ValueError('parametros invalidos') from exc
    out = [{k: r[k] for k in ('id', 'timestamp', 'rms', 'rms_ac', 'peak_to_peak', 'dominant_hz', 'alarm')} for r in rows]
    return {'origin': _origin(synthetic), 'asset': asset, 'point': point, 'unit': unit, 'rows': out,
            'limits': None if warning is None else {'warning': warning, 'danger': danger, 'metric': 'rms', 'source': 'operador'}}

def _load(db, record_id, synthetic):
    if isinstance(record_id, bool) or not isinstance(record_id, int): raise ValueError('id invalido')
    try:
        with closing(_ro(db)) as c: row = c.execute('SELECT fs,waveform,unit FROM measurements WHERE id=? AND synthetic=?', (record_id, int(bool(synthetic)))).fetchone()
    except sqlite3.Error as exc: raise ValueError('Banco sem tabela de medicoes ou ilegivel') from exc
    if row is None: raise ValueError('Medicao nao encontrada nesta origem')
    fs, raw, unit = row
    y = np.array([float(r['value']) for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))])
    return fs, y, unit

def _buckets(n, k): return np.array_split(np.arange(n), min(k, n))

def waveform(db, record_id, synthetic, max_points=1000):
    k = _points(max_points); fs, y, unit = _load(db, record_id, synthetic); t = np.arange(len(y)) / fs
    b = _buckets(len(y), k)
    return {'id': record_id, 'origin': _origin(synthetic), 'unit': unit, 'fs': fs, 'samples': len(y), 'xlabel': 'Tempo (s)',
            't': [float(t[i[0]]) for i in b], 'min': [float(y[i].min()) for i in b], 'max': [float(y[i].max()) for i in b]}

def spectrum(db, record_id, synthetic, window='hann', max_points=1500):
    k = _points(max_points)
    if window not in WINDOW_NAMES: raise ValueError('janela desconhecida')
    fs, y, unit = _load(db, record_id, synthetic); f, a, _ = _spectrum(y, fs, window)
    b = _buckets(len(f), k)                       # max-pooling: the displayed peak is never lower than the real one
    idx = [int(i[np.argmax(a[i])]) for i in b]
    return {'id': record_id, 'origin': _origin(synthetic), 'unit': unit, 'fs': fs, 'window': window, 'label': amplitude_label(window, unit),
            'note': SCALLOPING_NOTE, 'resolution_hz': fs / len(y), 'bins': len(f), 'f': [float(f[i]) for i in idx], 'a': [float(a[i]) for i in idx]}
