"""Local independent waveform report. No proprietary report compatibility."""
import argparse
import csv
import hashlib
import html
import io
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone
from diagnostics import VERSION
from history import utc_timestamp
from mhm import analyze
from spectrum_lab import SCALLOPING_NOTE

MAX_ROWS = 1000
MAX_WAVE_BYTES = 32 * 1024 * 1024
NOTICE = ('Origem e parâmetros físicos declarados pelo operador; integridade local não comprova '
          'autenticidade, calibração ou equivalência com o programa original. '
          'Limites manuais de RMS total, não diagnóstico de falha nem norma industrial.')


def build_report(db, *, asset, point, unit, synthetic, warning=None, danger=None):
    if type(synthetic) is not bool or not all(isinstance(x, str) and x.strip() for x in (asset, point, unit)):
        raise ValueError('Selecione equipamento, ponto, unidade e origem explicitamente')
    if (warning is None) != (danger is None) or (warning is not None and not (
            math.isfinite(warning) and math.isfinite(danger) and 0 <= warning < danger)):
        raise ValueError('Limites RMS inválidos')
    rows = []
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro', uri=True)) as c:
        c.execute('PRAGMA query_only=ON')
        c.execute('BEGIN')
        has_audit = c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='import_audit'").fetchone()
        query = '''SELECT id,timestamp,fs,sha256,length(waveform),metrics FROM measurements
                   WHERE asset=? AND point=? AND unit=? AND synthetic=? LIMIT ?'''
        entries = c.execute(query, (asset, point, unit, int(synthetic), MAX_ROWS+1)).fetchall()
        if not entries or len(entries) > MAX_ROWS:
            raise ValueError('Série vazia ou limite de registros excedido')
        for mid, stamp, fs, digest, size, stored in entries:
            if size is None or not 0 < size <= MAX_WAVE_BYTES:
                raise ValueError('Forma de onda vazia ou grande demais')
            raw = c.execute('SELECT waveform FROM measurements WHERE id=?',(mid,)).fetchone()[0]
            actual = hashlib.sha256(raw).hexdigest()
            events = c.execute('SELECT sha256,byte_count,synthetic FROM import_audit WHERE measurement_id=?',(mid,)).fetchall() if has_audit else []
            if actual != digest or any(e != (actual, size, int(synthetic)) for e in events):
                raise ValueError('Integridade da medição divergente')
            reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')), strict=True)
            if reader.fieldnames != ['value']:
                raise ValueError('Formato de onda não reconhecido')
            values = []
            for r in reader:
                if None in r or r['value'] is None or not r['value'].strip():
                    raise ValueError('Amostra inválida')
                values.append(float(r['value']))
            metrics, _, _ = analyze(values, fs)
            saved = json.loads(stored)
            if not isinstance(saved, dict) or set(saved) != set(metrics):
                raise ValueError('Métricas armazenadas incompatíveis')
            for k, v in metrics.items():
                s = saved[k]
                if v is None:
                    equal = s is None
                else:
                    equal = type(s) in (int, float) and math.isfinite(s) and math.isclose(v,s,rel_tol=1e-9,abs_tol=1e-12)
                if not equal:
                    raise ValueError('Métricas armazenadas divergentes')
            state = ('SEM_LIMITES' if warning is None else 'CRITICO' if metrics['rms'] >= danger
                     else 'ATENCAO' if metrics['rms'] >= warning else 'ABAIXO_DO_LIMITE')
            rows.append(dict(id=mid,timestamp=utc_timestamp(stamp),sample_rate_hz=fs,samples=len(values),
                             sha256=actual,import_events=len(events),integrity='ok' if events else 'legacy_untracked',
                             metrics=metrics,threshold_state=state))
    rows.sort(key=lambda r:(r['timestamp'],r['id']))
    return dict(format=1,version=VERSION,generated_at=datetime.now(timezone.utc).isoformat(),
                asset=asset,point=point,unit=unit,origin='synthetic' if synthetic else 'declared-real',
                limits=None if warning is None else dict(warning=warning,danger=danger,metric='rms_total',unit=unit,source='operator'),
                method='FFT retangular, amplitude de pico; RMS total inclui DC. '+SCALLOPING_NOTE,notice=NOTICE,rows=rows)


def render_html(report):
    esc = lambda v: html.escape(str(v),quote=True)
    body = []
    for row in report['rows']:
        m = row['metrics']
        fields = [row['id'],row['timestamp'],row['samples'],row['sample_rate_hz'],f"{m['rms']:.8g}",
                  f"{m['peak_to_peak']:.8g}", '—' if m['dominant_hz'] is None else f"{m['dominant_hz']:.8g}",
                  row['threshold_state'],row['integrity'],row['import_events'],row['sha256']]
        body.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in fields)+'</tr>')
    limits=report['limits']
    limit_text='Não configurados' if limits is None else f"Atenção ≥ {limits['warning']}; crítico ≥ {limits['danger']} {report['unit']}"
    headers=['ID','Data UTC','Amostras','Taxa (Hz)','RMS total','Pico a pico','Dominante (Hz)','Limite','Integridade','Eventos','SHA-256']
    return ('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Relatório de vibração</title>'
            '<style>body{font:14px Arial,sans-serif;margin:2rem;color:#18344e}table{border-collapse:collapse;width:100%}'
            'th,td{border:1px solid #bccbd6;padding:.5rem;text-align:left;overflow-wrap:anywhere}th{background:#e3edf5}'
            'td:last-child{font:10px monospace;max-width:160px}@media print{body{margin:0}tr{break-inside:avoid}}</style>'
            '<h1>Relatório técnico de vibração</h1><p>Versão '+esc(report['version'])+' | '+esc(report['generated_at'])+'</p>'
            '<h2>'+esc(report['asset'])+' / '+esc(report['point'])+'</h2><p>Unidade: '+esc(report['unit'])+' | Origem: '+esc(report['origin'])+'</p>'
            '<p>'+esc(report['notice'])+'</p><p>Limites: '+esc(limit_text)+'</p><p>Método: '+esc(report['method'])+'</p>'
            '<table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table></html>')


def export_report(report, path, *, format):
    if format == 'json':
        content=json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)
    elif format == 'html':
        content=render_html(report)
    else:
        raise ValueError('Formato inválido')
    path=Path(path)
    with path.open('x',encoding='utf-8') as f:
        try:
            f.write(content)
        except BaseException:
            f.close();path.unlink();raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',required=True);p.add_argument('--asset',required=True);p.add_argument('--point',required=True);p.add_argument('--unit',required=True)
    p.add_argument('--origin',required=True,choices=('synthetic','declared-real'));p.add_argument('--warning',type=float);p.add_argument('--danger',type=float)
    p.add_argument('--format',required=True,choices=('html','json'));p.add_argument('--output',required=True)
    a=p.parse_args();report=build_report(a.db,asset=a.asset,point=a.point,unit=a.unit,synthetic=a.origin=='synthetic',warning=a.warning,danger=a.danger)
    export_report(report,a.output,format=a.format)

if __name__=='__main__': main()
