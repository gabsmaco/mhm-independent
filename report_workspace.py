"""Read-only report workspace; export is explicit and recalculates a fresh snapshot."""
import sqlite3
from contextlib import closing
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from technical_report import build_report, export_report, NOTICE


def list_series(db, synthetic):
    if type(synthetic) is not bool:
        raise ValueError('Origem inválida')
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True,timeout=2)) as c:
        c.execute('PRAGMA query_only=ON')
        rows=c.execute('SELECT DISTINCT asset,point,unit FROM measurements WHERE synthetic=? ORDER BY asset,point,unit LIMIT 1001',(int(synthetic),)).fetchall()
    if len(rows)>1000:
        raise ValueError('Mais de 1000 séries; selecione um banco menor')
    return rows


class ReportWorkspace(ttk.Frame):
    def __init__(self,root,db,synthetic=True):
        super().__init__(root,padding=12);self.pack(fill='both',expand=True)
        self.root=root;self.db=Path(db);self.keys=[]
        self.origin=tk.StringVar(root,value='synthetic' if synthetic else 'declared-real')
        self.warning=tk.StringVar(root);self.danger=tk.StringVar(root)
        self.status=tk.StringVar(root)
        root.title('Relatórios técnicos | MHM independente');root.geometry('1000x660');root.minsize(700,480)
        tk.Label(self,text='  Relatórios técnicos de vibração',bg='#18344e',fg='white',font=('TkDefaultFont',17,'bold'),anchor='w',pady=12).pack(fill='x')
        ttk.Label(self,text=NOTICE,wraplength=650).pack(anchor='w',pady=8)
        form=ttk.LabelFrame(self,text='Série e limites manuais',padding=8);form.pack(fill='x');form.columnconfigure(1,weight=1)
        ttk.Label(form,text='Origem').grid(row=0,column=0,sticky='w')
        origins=ttk.Combobox(form,textvariable=self.origin,values=('synthetic','declared-real'),state='readonly');origins.grid(row=0,column=1,sticky='ew');origins.bind('<<ComboboxSelected>>',lambda e:self.refresh())
        ttk.Button(form,text='Atualizar séries',command=self.refresh).grid(row=0,column=2,padx=5)
        ttk.Label(form,text='Equipamento / ponto / unidade').grid(row=1,column=0,sticky='w')
        self.series=ttk.Combobox(form,state='readonly');self.series.grid(row=1,column=1,columnspan=2,sticky='ew',pady=4)
        self.series.bind('<<ComboboxSelected>>',lambda e:self.clear('Série alterada. Gere uma nova prévia.'))
        ttk.Label(form,text='Atenção RMS').grid(row=2,column=0,sticky='w');ttk.Entry(form,textvariable=self.warning).grid(row=2,column=1,sticky='ew')
        ttk.Label(form,text='Crítico RMS').grid(row=3,column=0,sticky='w');ttk.Entry(form,textvariable=self.danger).grid(row=3,column=1,sticky='ew')
        ttk.Label(form,text='Ambos vazios = sem limites.').grid(row=4,column=1,sticky='w')
        bar=ttk.Frame(self);bar.pack(fill='x',pady=8)
        ttk.Button(bar,text='Gerar prévia',command=self.preview).pack(side='left',padx=3)
        for fmt in ('html','json'):
            ttk.Button(bar,text='Exportar '+fmt.upper(),command=lambda f=fmt:self.choose_export(f)).pack(side='left',padx=3)
        self.table=ttk.Treeview(self,columns=('date','rms','peak','state','integrity'),show='headings')
        for key,title,w in [('date','Data UTC',190),('rms','RMS total',90),('peak','Pico a pico',90),('state','Estado do limite',160),('integrity','Integridade',130)]:
            self.table.heading(key,text=title);self.table.column(key,width=w)
        self.table.pack(fill='both',expand=True)
        ttk.Label(self,textvariable=self.status,wraplength=650).pack(fill='x',pady=5)
        for v in (self.warning,self.danger):v.trace_add('write',lambda *_:self.clear('Limites alterados. Gere nova prévia.'))
        self.refresh()
    def clear(self,msg):
        self.table.delete(*self.table.get_children());self.status.set(msg)
    def refresh(self):
        self.keys=[];self.series.set('');self.series.configure(values=());self.clear('Atualizando séries...')
        try:
            self.keys=list_series(self.db,self.origin.get()=='synthetic')
        except (sqlite3.Error,OSError,ValueError):
            self.status.set('Banco indisponível ou incompatível. Nenhum arquivo foi criado.');return False
        self.series.configure(values=[f'{i+1} | {a} / {p} / {u}' for i,(a,p,u) in enumerate(self.keys)])
        if self.keys:self.series.current(0)
        self.status.set(f'{len(self.keys)} séries. Selecione e gere a prévia.');return True
    def make_report(self):
        i=self.series.current()
        if not 0<=i<len(self.keys):raise ValueError('Selecione uma série')
        a,p,u=self.keys[i];w=self.warning.get().strip();d=self.danger.get().strip()
        if bool(w)!=bool(d):raise ValueError('Informe ambos os limites ou nenhum')
        return build_report(self.db,asset=a,point=p,unit=u,synthetic=self.origin.get()=='synthetic',warning=float(w) if w else None,danger=float(d) if d else None)
    def show(self,r):
        self.clear(f"{len(r['rows'])} medições | {r['unit']} | {r['origin']}")
        for row in r['rows']:
            m=row['metrics'];self.table.insert('','end',values=(row['timestamp'],f"{m['rms']:.8g}",f"{m['peak_to_peak']:.8g}",row['threshold_state'],row['integrity']))
    def preview(self):
        self.clear('Gerando prévia...')
        try:r=self.make_report();self.show(r);return True
        except (ValueError,sqlite3.Error,OSError,TypeError,OverflowError):self.clear('Não foi possível validar a série ou os limites.');return False
    def save(self,path,fmt):
        self.clear('Validando relatório...')
        try:r=self.make_report();export_report(r,path,format=fmt);self.show(r);self.status.set('Relatório exportado localmente. Revise antes de compartilhar.');return True
        except (ValueError,sqlite3.Error,OSError,TypeError,OverflowError):self.clear('Exportação recusada: dados inválidos ou destino existente/indisponível.');return False
    def choose_export(self,fmt):
        if self.origin.get()=='declared-real' and not messagebox.askyesno('Dados declarados reais','O relatório pode conter informações industriais. Confirma a exportação local autorizada?',parent=self.root):return False
        p=filedialog.asksaveasfilename(parent=self.root,defaultextension='.'+fmt,filetypes=[(fmt.upper(),'*.'+fmt)],confirmoverwrite=False)
        return self.save(p,fmt) if p else False
