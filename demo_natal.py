"""Roteiro executavel da demonstracao (25/12): importar -> analisar -> salvar -> tendencia -> relatorio -> backup/restauracao.

TODOS os dados sao SINTETICOS (demo_data.py, semente fixa). Nao ha amostra, hardware nem protocolo CSI: o status CSI e impresso
no fim, sem simulacao. Escreve apenas numa pasta nova informada pelo usuario; nunca sobrescreve."""
import argparse, json, sqlite3, sys, time
from contextlib import closing
from pathlib import Path
import audit, backup, demo_data, technical_report
from app_core import export_panel

CSI_STATUS = ('CSI: SEM integracao. Modelo e protocolo desconhecidos; nenhuma amostra autorizada recebida; nenhuma leitura, escrita ou transporte fisico. '
              'Evidencia atual: estatica e sintetica, nenhuma fisica. Plano: importar amostra autorizada offline (capture_bundle/receive_bundle) e validar contra referencia.')


def run(folder, *, days=20, samples=1024, out=print):
    folder = Path(folder)
    if folder.exists() and any(folder.iterdir()): raise FileExistsError('a pasta de saida deve estar vazia ou nao existir')
    folder.mkdir(parents=True, exist_ok=True); steps = []; db = folder / 'demo.sqlite'
    def step(name, fn):
        t = time.perf_counter(); r = fn(); steps.append({'step': name, 'seconds': round(time.perf_counter() - t, 2)}); out(f'[ok] {name}'); return r
    info = step('1. importar medicoes sinteticas (banco novo)', lambda: demo_data.build(db, days=days, samples=samples))
    aud = step('2. auditoria SHA-256 das importacoes', lambda: audit.verify(db))
    bad = [r for r in aud if r.get('status') in ('mismatch', 'orphan')] if isinstance(aud, list) else []
    if bad: raise RuntimeError('auditoria inconsistente')
    asset, point = demo_data.FAULT_POINT
    rep = step('3. analisar e consultar tendencia (ponto com degradacao)', lambda: technical_report.build_report(db, asset=asset, point=point, unit=demo_data.UNIT, synthetic=True))
    step('4. gerar relatorio HTML e JSON', lambda: (technical_report.export_report(rep, folder / 'relatorio.html', format='html'), technical_report.export_report(rep, folder / 'relatorio.json', format='json')))
    step('5. gerar painel', lambda: export_panel(db, folder / 'painel.html', True))
    bak = folder / 'backup.sqlite'; rest = folder / 'restaurado.sqlite'
    step('6. backup verificado', lambda: backup.snapshot(db, bak))
    step('7. restauracao em destino novo', lambda: backup.snapshot(bak, rest, purpose='restore'))
    with closing(sqlite3.connect(rest.as_uri() + '?mode=ro', uri=True)) as c:
        n = c.execute('SELECT COUNT(*) FROM measurements').fetchone()[0]; ok = c.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
    if n != info['measurements'] or not ok: raise RuntimeError('restauracao nao confere')
    out(f'restaurado: {n} medicoes, integridade ok'); out(CSI_STATUS)
    result = {'synthetic': True, 'measurements': n, 'steps': steps, 'csi': CSI_STATUS, 'files': sorted([p.name for p in folder.iterdir()] + ['roteiro.json'])}
    (folder / 'roteiro.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8'); return result


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0]); p.add_argument('folder'); a = p.parse_args()
    try: run(a.folder)
    except (OSError, ValueError, RuntimeError) as exc: sys.exit(f'Erro: {exc}')


if __name__ == '__main__': main()
