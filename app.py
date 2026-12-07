"""Local desktop importer; no network listener, no proprietary formats."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime
import tempfile, webbrowser, json
from batch_import import run as run_batch
from mhm import ingest
from dashboard import render
from backup import snapshot
from diagnostics import export as export_diagnostics
from audit import verify
from scalar_audit import verify_scalars
import sqlite3
from contextlib import closing
from scalar_history import ingest_scalars
from collections import Counter
from route_store import import_route, list_routes, export_saved
from tkinter import simpledialog
from route_review import review
from bundle_import import inventory, import_scalar, import_waveform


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


def main(smoke=False, root=None, initial_db=None, initial_synthetic=True, run_loop=True):
    root=root if root is not None else tk.Tk(); root.title('MHM independente — importador local'); root.geometry('800x580')
    frame=ttk.Frame(root,padding=20); frame.pack(fill='both',expand=True); frame.columnconfigure(1,weight=1)
    ttk.Label(frame,text='Importação de medições CSV',font=('TkDefaultFont',16,'bold')).grid(row=0,column=0,columnspan=3,sticky='w',pady=8)
    defaults={'Banco SQLite':str(initial_db if initial_db is not None else Path.home()/'mhm.sqlite'),'Arquivo CSV':'','Equipamento':'','Ponto':'','Taxa (Hz)':'','Unidade':'','Data ISO com fuso':''}
    values={k:tk.StringVar(value=v) for k,v in defaults.items()}
    for i,(k,v) in enumerate(values.items(),1):
        ttk.Label(frame,text=k).grid(row=i,column=0,sticky='w',pady=5); ttk.Entry(frame,textvariable=v).grid(row=i,column=1,sticky='ew',padx=8)
    def choose(k,save=False):
        p=(filedialog.asksaveasfilename(defaultextension='.sqlite') if save else filedialog.askopenfilename(filetypes=[('CSV','*.csv'),('Todos','*')]))
        if p: values[k].set(p)
    ttk.Button(frame,text='Escolher',command=lambda:choose('Banco SQLite',True)).grid(row=1,column=2)
    ttk.Button(frame,text='Escolher',command=lambda:choose('Arquivo CSV')).grid(row=2,column=2)
    synthetic=tk.BooleanVar(value=initial_synthetic); ttk.Checkbutton(frame,text='Dados sintéticos (desmarque apenas para origem declarada)',variable=synthetic).grid(row=8,column=0,columnspan=3,sticky='w',pady=8)
    status=tk.StringVar(value='CSV neutro: uma coluna value; informe taxa e fuso reais.')
    def run_import():
        try:
            i,m,_,_=import_measurement(*(v.get() for v in values.values()),synthetic.get())
            status.set(f'Registro {i} | RMS {m["rms"]:.6g} | dominante {m["dominant_hz"]} Hz')
        except Exception as e: messagebox.showerror('Importação não concluída',str(e))
    def batch():
        manifest=filedialog.askopenfilename(title='Manifesto neutro CSV',filetypes=[('CSV','*.csv')])
        if not manifest: return
        output=filedialog.asksaveasfilename(title='Novo relatório JSON do lote',defaultextension='.json',filetypes=[('JSON','*.json')])
        if not output: return
        if not messagebox.askyesno('Confirmar lote','A origem sintética ou declarada será definida por cada linha do manifesto. O lote pode importar parcialmente. Continuar?'): return
        try:
            ok, errors=import_batch(values['Banco SQLite'].get(),manifest,output)
            status.set(f'Lote: {ok} linhas aceitas, {errors} erros. Relatório: {output}')
        except Exception as e: messagebox.showerror('Lote não concluído',str(e))
    def panel():
        try:
            folder=Path(tempfile.mkdtemp(prefix='mhm-painel-')); p=folder/'painel.html'
            export_panel(values['Banco SQLite'].get(),p,synthetic.get()); webbrowser.open(p.as_uri()); status.set(f'Painel local: {p}')
        except Exception as e: messagebox.showerror('Painel não concluído',str(e))
    ttk.Button(frame,text='Importar medição',command=run_import).grid(row=9,column=0,sticky='w',pady=8)
    ttk.Button(frame,text='Abrir painel',command=panel).grid(row=9,column=1,sticky='w')
    ttk.Button(frame,text='Importar lote CSV',command=batch).grid(row=9,column=2,sticky='w')
    def backup_action():
        output=filedialog.asksaveasfilename(title='Novo backup SQLite',defaultextension='.sqlite')
        if not output: return
        try:
            snapshot(values['Banco SQLite'].get(),output)
            status.set(f'Backup verificado: {output}')
        except Exception as e: messagebox.showerror('Backup não concluído',str(e))
    def audit_action():
        output=filedialog.asksaveasfilename(title='Novo relatório de auditoria',defaultextension='.json')
        if not output: return
        try:
            counts=export_audit(values['Banco SQLite'].get(),output)
            summary=', '.join(f'{k}: {v}' for k,v in sorted(counts.items())) or 'sem registros'
            status.set(f'Auditoria: {summary}. {output}')
            if any(k!='ok' for k in counts):
                messagebox.showwarning('Auditoria com ressalvas',summary)
        except Exception as e: messagebox.showerror('Auditoria não concluída',str(e))
    ttk.Button(frame,text='Criar backup',command=backup_action).grid(row=10,column=0,sticky='w')
    ttk.Button(frame,text='Verificar auditoria',command=audit_action).grid(row=10,column=1,sticky='w')
    def scalar_action():
        source=filedialog.askopenfilename(title='Histórico escalar neutro CSV',filetypes=[('CSV','*.csv')])
        if not source: return
        if not messagebox.askyesno('Confirmar histórico','A origem é definida por cada linha do CSV. Continuar?'): return
        try:
            result=ingest_scalars(values['Banco SQLite'].get(),source)
            status.set(f"Histórico: {result['inserted']} novos de {result['accepted']} registros. Abra o painel para consultar.")
        except Exception as e: messagebox.showerror('Histórico não importado',str(e))
    ttk.Button(frame,text='Importar histórico escalar',command=scalar_action).grid(row=10,column=2,sticky='w')
    ttk.Label(frame,textvariable=status,wraplength=680).grid(row=11,column=0,columnspan=3,sticky='w',pady=8)
    ttk.Label(frame,text='Protótipo não homologado. Não conecta diretamente ao CSI.').grid(row=12,column=0,columnspan=3,sticky='w')
    def route_action():
        source=filedialog.askopenfilename(title='Rota neutra CSV',filetypes=[('CSV','*.csv')])
        if not source: return
        name=simpledialog.askstring('Rota','Nome da rota:')
        if name is None: return
        try:
            i=import_route(values['Banco SQLite'].get(),source,name)
            status.set(f'Rota local {i} salva. Não transfere ao CSI.')
        except Exception as e: messagebox.showerror('Rota não importada',str(e))
    def route_view():
        try:
            db=values['Banco SQLite'].get(); rows=list_routes(db)
            win=tk.Toplevel(root); win.title('Rotas locais — formato neutro'); win.geometry('720x400')
            table=ttk.Treeview(win,columns=('asset','point','unit','hz','samples'),show='tree headings')
            for col in ('asset','point','unit','hz','samples'):
                table.heading(col,text=col); table.column(col,width=95)
            table.column('#0',width=210); table.pack(fill='both',expand=True)
            for r in rows:
                parent=table.insert('', 'end',iid=str(r['id']),text=r['name'])
                for p in r['route']['points']:
                    table.insert(parent,'end',text=str(p['sequence']),values=(p['asset'],p['point'],p['unit'],p['sample_rate_hz'],p['samples']))
            def save():
                selection=table.selection()
                if not selection: return
                key=table.parent(selection[0]) or selection[0]
                output=filedialog.asksaveasfilename(defaultextension='.json',parent=win)
                if not output: return
                try: export_saved(db,int(key),output)
                except Exception as e: messagebox.showerror('Exportação não concluída',str(e),parent=win)
            ttk.Button(win,text='Exportar rota selecionada (JSON neutro)',command=save).pack()
            def inspect_route():
                selection=table.selection()
                if not selection: return
                key=int(table.parent(selection[0]) or selection[0])
                origin=synthetic.get()
                try:
                    result=review(db,key,origin)
                    detail=tk.Toplevel(win); detail.title('Candidatos históricos — rota '+str(key)); detail.geometry('850x420')
                    ttk.Label(detail,text=('Origem: sintética' if origin else 'Origem: declarada real')+' | '+result['note'],wraplength=800).pack(pady=8)
                    cols=('Seq','Equipamento','Ponto','Unidade','Compatíveis','Incompatíveis','Escalares')
                    grid=ttk.Treeview(detail,columns=cols,show='headings')
                    for col in cols:
                        grid.heading(col,text=col); grid.column(col,width=110)
                    for row in review_rows(result): grid.insert('', 'end',values=row)
                    grid.pack(fill='both',expand=True)
                    def save_review():
                        output=filedialog.asksaveasfilename(parent=detail,defaultextension='.json')
                        if not output: return
                        try:
                            save_review_result(result,output)
                        except Exception as e: messagebox.showerror('Exportação não concluída',str(e),parent=detail)
                    ttk.Button(detail,text='Exportar revisão exibida (JSON)',command=save_review).pack()
                except Exception as e: messagebox.showerror('Revisão indisponível',str(e),parent=win)
            ttk.Button(win,text='Revisar candidatos históricos da rota',command=inspect_route).pack()

        except Exception as e: messagebox.showerror('Rotas indisponíveis',str(e))
    ttk.Button(frame,text='Importar rota CSV',command=route_action).grid(row=13,column=0,sticky='w')
    ttk.Button(frame,text='Consultar rotas',command=route_view).grid(row=13,column=1,sticky='w')
    def bundle_action():
        source=filedialog.askopenfilename(title='Pacote de captura ZIP',filetypes=[('ZIP','*.zip')])
        if not source: return
        try:
            report=inventory(source)
            win=tk.Toplevel(root); win.title('Inventário de captura — origem declarada'); win.geometry('760x400')
            origin=report['metadata']['origin']
            ttk.Label(win,text=f'Origem declarada: {origin} (não autenticada)').pack()
            tree=ttk.Treeview(win,columns=('kind',),show='tree headings',selectmode='browse')
            tree.heading('#0',text='Arquivo original'); tree.heading('kind',text='Formato identificado')
            tree.pack(fill='both',expand=True)
            entries=report['files']
            for i,e in enumerate(entries): tree.insert('', 'end',iid=str(i),text=e['path'],values=(e['text_kind'],))
            db=values['Banco SQLite'].get()
            def selected_import():
                selection=tree.selection()
                if not selection: return
                e=entries[int(selection[0])]
                if e['text_kind'] not in ('neutral_scalar_csv','neutral_waveform_csv'):
                    messagebox.showwarning('Formato não suportado','Somente CSV neutro reconhecido pode ser importado.',parent=win); return
                if not messagebox.askyesno('Confirmar importação',f"Importar {e['path']} no banco {db}? Origem declarada: {origin}",parent=win): return
                try:
                    if e['text_kind']=='neutral_waveform_csv':
                        keys=('Equipamento','Ponto','Taxa (Hz)','Unidade','Data ISO com fuso')
                        args=[]
                        for key in keys:
                            val=simpledialog.askstring('Metadados da forma de onda',key,initialvalue=values[key].get(),parent=win)
                            if val is None: return
                            args.append(val.strip())
                        result=import_waveform(source,e['path'],db,*args)
                        status.set(f"Forma de onda ID {result['id']} — FFT calculada.")
                    else:
                        result=import_scalar(source,e['path'],db)
                        status.set(f"Pacote: {result['inserted']} novos de {result['accepted']} registros.")
                    messagebox.showinfo('Importação concluída',status.get(),parent=win)
                except Exception as exc: messagebox.showerror('Importação não concluída',str(exc),parent=win)
            ttk.Button(win,text='Importar CSV selecionado',command=selected_import).pack()
        except Exception as exc: messagebox.showerror('Pacote inválido',str(exc))
    ttk.Button(frame,text='Receber pacote ZIP',command=bundle_action).grid(row=13,column=2,sticky='w')
    def diagnostic_action():
        output=filedialog.asksaveasfilename(title='Novo ZIP de diagnóstico',defaultextension='.zip')
        if not output: return
        if not messagebox.askyesno('Diagnóstico','Exportar somente versões, sistema e estado do banco, sem medições, nomes ou caminhos?'): return
        try:
            result=export_diagnostics(values['Banco SQLite'].get(),output)
            status.set('Diagnóstico criado. Estado do banco: '+result['database']['status']+'. Revise antes de compartilhar.')
        except Exception:
            messagebox.showerror('Diagnóstico não concluído','Não foi possível criar o ZIP. Confira destino e permissões.')
    ttk.Button(frame,text='Exportar diagnóstico',command=diagnostic_action).grid(row=14,column=0,sticky='w')
    if smoke:
        try:
            root.update_idletasks()
            root.update()
            if not root.winfo_ismapped():
                raise RuntimeError("window not mapped")
        finally:
            root.destroy()
    elif run_loop:
        root.mainloop()
    else:
        return values, synthetic
if __name__=='__main__':
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == '--self-test':
        from acceptance import write_report
        try:
            write_report(sys.argv[2])
        except Exception:
            sys.exit(1)
    elif len(sys.argv) == 3 and sys.argv[1] == '--gui-test':
        from acceptance import write_gui_report
        try:
            write_gui_report(sys.argv[2], lambda: main(smoke=True))
        except Exception:
            sys.exit(1)
    elif len(sys.argv) == 1:
        main()
    else:
        sys.exit(2)
