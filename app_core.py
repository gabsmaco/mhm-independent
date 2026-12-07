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
import alert_log


def import_measurement(db, path, asset, point, fs, unit, timestamp, synthetic):
    return ingest(db, path, asset.strip(), point.strip(), float(fs), unit.strip(), timestamp.strip(), synthetic)


def export_panel(db, output, synthetic):
    content = render(db, synthetic)
    with open(output, 'x', encoding='utf-8') as f:
        f.write(content)


def import_batch(db, manifest, output):
    # Reserve the report before changing the database; never overwrite a report.
    with open(output, 'x', encoding='utf-8') as f:
        try: results = run_batch(db, manifest)
        except Exception as exc:
            alert_log.event('MHM-2002', 'lote rejeitado: ' + alert_log.sanitize_exception(exc), component='import', level=None if isinstance(exc, ValueError) else 'ERROR', exc=type(exc).__name__)
            raise
        json.dump(results, f, ensure_ascii=False, indent=2)
    ok, errors = sum(r['status']=='ok' for r in results), sum(r['status']=='error' for r in results)
    alert_log.event('MHM-2003', 'lote concluido', component='import', level='WARNING' if errors else 'INFO', ok=ok, errors=errors)   # counts only: no names, no values
    return ok, errors


def export_audit(db, output):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    try:
        results = verify(db) if 'measurements' in tables else []
        results += verify_scalars(db)
    except sqlite3.DatabaseError as exc:
        alert_log.event('MHM-3001', 'auditoria nao conseguiu ler o banco: possivel dano', component='audit', exc=type(exc).__name__); raise
    counts = dict(Counter(row['status'] for row in results))
    with open(output, 'x', encoding='utf-8') as f:
        json.dump({'counts': counts, 'records': results}, f, ensure_ascii=False, indent=2)
    bad = counts.get('mismatch', 0) + counts.get('orphan', 0)
    alert_log.event('MHM-3002' if bad else 'MHM-3003', 'auditoria encontrou divergencias entre dados e registro de importacao' if bad else 'auditoria sem divergencias', component='audit',
                    ok=counts.get('ok', 0), mismatch=counts.get('mismatch', 0), orphan=counts.get('orphan', 0), legacy_untracked=counts.get('legacy_untracked', 0))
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
