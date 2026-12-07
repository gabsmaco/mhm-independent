"""Local offline HTML dashboard; independent CSV schema only."""
from contextlib import closing
import argparse, csv, html, io, sqlite3
from pathlib import Path
import numpy as np
from mhm import analyze
from spectrum_lab import SCALLOPING_NOTE
from history import history, trend
from scalar_history import read_scalars
from collections import defaultdict

def plot(x,y,title,xlabel,ylabel):
    x=np.asarray(x); y=np.asarray(y); lo=float(y.min()); hi=float(y.max()); span=hi-lo or 1; dx=float(x.max()-x.min()) or 1
    # Keep extrema in each bucket, in original order.
    indices=[]
    for b in np.array_split(np.arange(len(y)),min(600,len(y))):
        indices.extend(sorted(set([int(b[0]),int(b[-1]),int(b[y[b].argmin()]),int(b[y[b].argmax()])])))
    points=' '.join(f'{75+float(x[i]-x.min())/dx*690:.2f},{180-(float(y[i])-lo)/span*145:.2f}' for i in indices)
    return f'<section><h3>{html.escape(title)}</h3><svg viewBox="0 0 800 230" role="img" aria-label="{html.escape(title,quote=True)}"><path d="M75 25 V180 H765" fill="none" stroke="#64748b"/><polyline points="{points}" fill="none" stroke="#087e8b" stroke-width="1.5"/><g font-size="12" fill="currentColor"><text x="5" y="35">{hi:.5g}</text><text x="5" y="180">{lo:.5g}</text><text x="75" y="198">{x.min():.5g}</text><text x="710" y="198">{x.max():.5g}</text><text x="350" y="220">{html.escape(xlabel)}</text><text x="5" y="15">{html.escape(ylabel)}</text></g></svg></section>'

def render(db, synthetic=True):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    rows=history(db,synthetic=synthetic) if 'measurements' in tables else []
    scalars=read_scalars(db,synthetic) if 'scalar_history' in tables else []
    esc=lambda s:html.escape(str(s),quote=True)
    options=[]; panels=[]
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        for r in rows:
            i=r['id']; fs,raw=c.execute('SELECT fs,waveform FROM measurements WHERE id=?',(i,)).fetchone()
            y=np.array([float(v['value']) for v in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))])
            m,f,a=analyze(y,fs); h=trend(rows,r['asset'],r['point'],r['unit']); label=esc(f"{r['asset']} / {r['point']} / {r['timestamp']} / {r['unit']}")
            options.append(f'<option value="m{i}">{label}</option>')
            table=''.join(f"<tr><td>{esc(v['timestamp'])}</td><td>{v['rms']:.6g}</td></tr>" for v in h)
            panels.append(f'<article id="m{i}" hidden><h2>{label}</h2><p>RMS: {m["rms"]:.6g} {esc(r["unit"])} | Pico a pico: {m["peak_to_peak"]:.6g} | Frequência dominante: {esc(m["dominant_hz"])} Hz</p>'+plot(np.arange(len(y))/fs,y,'Forma de onda','Tempo (s)',r['unit'])+plot(f,a,'Espectro FFT retangular','Hz',r['unit']+' pico')+f'<p><small>Espectro: FFT janela retangular, amplitude de pico. {esc(SCALLOPING_NOTE)}</small></p>'+plot(np.arange(len(h))+1,[v['rms'] for v in h],'Tendência RMS','Ordem cronológica',r['unit'])+f'<table><thead><tr><th>Data UTC</th><th>RMS</th></tr></thead><tbody>{table}</tbody></table></article>')
    groups=defaultdict(list)
    for r in scalars:
        groups[(r['asset'],r['point'],r['unit'],r['metric'])].append(r)
    for i,((asset,point,unit,metric),records) in enumerate(sorted(groups.items())):
        label=esc(f'{asset} / {point} / {unit} / {metric} (escalar importado)')
        options.append(f'<option value="s{i}">{label}</option>')
        table=''.join(f"<tr><td>{esc(r['timestamp'])}</td><td>{r['value']:.6g}</td><td>{esc(r['source_name'])}:{r['source_line']}</td></tr>" for r in records)
        panels.append(f'<article id="s{i}" hidden><h2>{label}</h2><p>Histórico escalar importado; sem forma de onda ou FFT disponível.</p>'+plot(np.arange(len(records))+1,[r['value'] for r in records],'Tendência escalar: '+metric,'Ordem cronológica',unit)+f'<table><thead><tr><th>Data UTC</th><th>Valor</th><th>Origem</th></tr></thead><tbody>{table}</tbody></table></article>')
    mode='DADOS SINTÉTICOS' if synthetic else 'ORIGEM DECLARADA — NÃO VERIFICADA'
    return '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>MHM independente</title><style>body{font:16px system-ui;max-width:1100px;margin:32px auto;padding:0 20px;color:#183047;background:#f1f5f9}section,article{background:white;padding:16px;margin:12px 0;border-radius:8px}svg{width:100%;max-height:260px}select{width:100%;padding:12px}td,th{padding:8px;text-align:left}table{border-collapse:collapse}td{border-top:1px solid #ddd}</style><h1>MHM independente</h1><p>'+mode+' | Protótipo não homologado</p><label for="pick">Equipamento / ponto / medição</label><select id="pick">'+''.join(options)+'</select>'+(''.join(panels) if panels else '<p>Nenhuma medição nesta categoria.</p>')+'''<script>const p=document.getElementById('pick');function show(){document.querySelectorAll('article').forEach(a=>a.hidden=a.id!==p.value)}p.addEventListener('change',show);show();</script></html>'''

def main():
    p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--output',required=True);p.add_argument('--declared-real',action='store_true');a=p.parse_args()
    with open(a.output,'x',encoding='utf-8') as f:f.write(render(a.db,not a.declared_real))
if __name__=='__main__':main()
