"""Headless core of the importer: no Tk. app.py (GUI) re-exports everything defined here."""
import json, sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from audit import verify
from batch_import import run as run_batch
from dashboard import render
from mhm import ingest
from route_review import review
from scalar_audit import verify_scalars


def import_measurement(db, path, asset, point, fs, unit, timestamp, synthetic):
    return ingest(db, path, asset.strip(), point.strip(), float(fs), unit.strip(), timestamp.strip(), synthetic)


def export_panel(db, output, synthetic):
    content = render(db, synthetic)
    with open(output, 'x', encoding='utf-8') as f:
        f.write(content)


def import_batch(db, manifest, output):
    # Reserve the report before changing the database; never overwrite a report.
    with open(output, 'x', encoding='utf-8') as f:
        results = run_batch(db, manifest)
        json.dump(results, f, ensure_ascii=False, indent=2)
    return sum(r['status']=='ok' for r in results), sum(r['status']=='error' for r in results)


def export_audit(db, output):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    results = verify(db) if 'measurements' in tables else []
    results += verify_scalars(db)
    counts = dict(Counter(row['status'] for row in results))
    with open(output, 'x', encoding='utf-8') as f:
        json.dump({'counts': counts, 'records': results}, f, ensure_ascii=False, indent=2)
    return counts


def export_route_review(db, route_id, synthetic, output):
    result = review(db, route_id, synthetic)
    save_review_result(result, output)
    return result


def save_review_result(result, output):
    with open(output, 'x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


def review_rows(result):
    return [(p['sequence'], p['asset'], p['point'], p['unit'],
             len(p['compatible_waveform_ids']), len(p['incompatible_waveform_ids']),
             p['scalar_records']) for p in result['points']]
