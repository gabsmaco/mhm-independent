"""Relatorio por rota: um resumo por ponto da rota salva, reutilizando o relatorio tecnico de cada ponto.

Os pontos vem do planejamento neutro da rota; as medicoes sao CANDIDATAS historicas (route_review): isto nao comprova que a rota foi
executada, nem calibracao ou coleta fisica. Ponto sem candidata aparece como tal, nunca como OK. Somente leitura; saida nova ('x')."""
import argparse, html, json, sqlite3, sys
from datetime import datetime, timezone
from pathlib import Path
from route_review import review
from technical_report import build_report, VERSION, NOTICE

NOTE = 'Candidatos historicos; nao comprova execucao da rota, calibracao ou coleta fisica. ' + NOTICE


def build(db, route_id, synthetic, *, warning=None, danger=None):
    rev = review(db, route_id, synthetic); points = []
    for p in rev['points']:
        base = dict(asset=p['asset'], point=p['point'], unit=p['unit'], planned_sample_rate_hz=p['sample_rate_hz'], planned_samples=p['samples'],
                    compatible=len(p['compatible_waveform_ids']), incompatible=len(p['incompatible_waveform_ids']), scalar_records=p['scalar_records'])
        if not p['compatible_waveform_ids']:
            points.append(dict(base, status='SEM_CANDIDATA', latest=None)); continue
        rep = build_report(db, asset=p['asset'], point=p['point'], unit=p['unit'], synthetic=synthetic, warning=warning, danger=danger)
        ids = set(p['compatible_waveform_ids']); row = [r for r in rep['rows'] if r['id'] in ids][-1]       # rows are sorted by time
        points.append(dict(base, status=row['threshold_state'], latest=dict(id=row['id'], timestamp=row['timestamp'], rms=row['metrics']['rms'], integrity=row['integrity'], sha256=row['sha256'])))
    counts = {}
    for p in points: counts[p['status']] = counts.get(p['status'], 0) + 1
    return dict(format=1, version=VERSION, generated_at=datetime.now(timezone.utc).isoformat(), route_id=rev['route_id'], origin='synthetic' if synthetic else 'declared-real',
                limits=None if warning is None else dict(warning=warning, danger=danger, metric='rms_total'), summary=counts, points=points, notice=NOTE)


def render_html(rep):
    e = lambda v: html.escape(str(v), quote=True); rows = []
    for p in rep['points']:
        l = p['latest']; rows.append('<tr>' + ''.join('<td>' + e(v) + '</td>' for v in (p['asset'], p['point'], p['unit'], p['status'], p['compatible'], p['incompatible'],
                                     '—' if l is None else l['timestamp'], '—' if l is None else f"{l['rms']:.6g}")) + '</tr>')
    lim = 'Nao configurados' if rep['limits'] is None else f"Atencao >= {rep['limits']['warning']}; critico >= {rep['limits']['danger']}"
    return ('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Relatorio por rota</title><style>body{font:14px Arial,sans-serif;margin:2rem;color:#18344e}'
            'table{border-collapse:collapse;width:100%}th,td{border:1px solid #bccbd6;padding:.5rem;text-align:left}th{background:#e3edf5}</style>'
            f'<h1>Relatorio por rota #{e(rep["route_id"])}</h1><p>Versao {e(rep["version"])} | {e(rep["generated_at"])} | Origem: {e(rep["origin"])}</p>'
            f'<p>{e(rep["notice"])}</p><p>Limites RMS: {e(lim)} | Resumo: {e(json.dumps(rep["summary"]))}</p><table><thead><tr>'
            + ''.join('<th>' + h + '</th>' for h in ('Ativo', 'Ponto', 'Unidade', 'Situacao', 'Candidatas', 'Incompativeis', 'Ultima (UTC)', 'RMS')) + '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></html>')


def export(rep, path, *, format):
    if format not in ('html', 'json'): raise ValueError('Formato invalido')
    content = render_html(rep) if format == 'html' else json.dumps(rep, ensure_ascii=False, allow_nan=False, indent=2)
    path = Path(path)
    with path.open('x', encoding='utf-8') as f:
        try: f.write(content)
        except BaseException: f.close(); path.unlink(); raise


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0]); p.add_argument('--db', required=True); p.add_argument('--route', type=int, required=True)
    p.add_argument('--origin', required=True, choices=('synthetic', 'declared-real')); p.add_argument('--warning', type=float); p.add_argument('--danger', type=float)
    p.add_argument('--format', required=True, choices=('html', 'json')); p.add_argument('--output', required=True); a = p.parse_args()
    try: export(build(a.db, a.route, a.origin == 'synthetic', warning=a.warning, danger=a.danger), a.output, format=a.format)
    except sqlite3.OperationalError as exc: sys.exit('Erro: banco sem rotas salvas ou ilegivel' if 'neutral_routes' in str(exc) else 'Erro: banco indisponivel')
    except (ValueError, OSError) as exc: sys.exit(f'Erro: {exc}')

if __name__ == '__main__': main()
