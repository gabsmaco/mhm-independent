"""Local read-only viewer of neutral oil CSV; no vendor compatibility implied."""
import csv
import tkinter as tk
from tkinter import ttk, filedialog
from datetime import datetime
from oil_trend import read_samples, summarize

class OilWorkspace(ttk.Frame):
    def __init__(self, root, synthetic=True):
        super().__init__(root, padding=12)
        self.pack(fill='both', expand=True)
        root.title('MHM independente | Análise de óleo')
        root.geometry('1040x720'); root.minsize(760, 570)
        self.groups={}; self.keys=[]; self.limits={}; self.source=None
        self.origin=tk.BooleanVar(root, value=synthetic)
        self.status=tk.StringVar(root,value='Abra um CSV neutro. Nenhum banco será alterado.')
        self.low=tk.StringVar(root); self.high=tk.StringVar(root)
        tk.Label(self,text='  Análise de óleo  /  Histórico e tendências',bg='#18344e',fg='white',font=('TkDefaultFont',16,'bold'),anchor='w',pady=10).pack(fill='x')
        bar=ttk.Frame(self);bar.pack(fill='x',pady=8)
        ttk.Button(bar,text='Abrir CSV',command=self.choose).pack(side='left')
        ttk.Checkbutton(bar,text='Dados sintéticos',variable=self.origin,command=self.refresh).pack(side='left',padx=10)
        ttk.Label(bar,text='Origem declarada no arquivo; sem homologação OilView.').pack(side='left')
        self.series=ttk.Combobox(self,state='readonly'); self.series.pack(fill='x',pady=4)
        self.series.bind('<<ComboboxSelected>>',lambda e:self.show_series())
        limits=ttk.Frame(self);limits.pack(fill='x',pady=5)
        for label,var in [('Mínimo',self.low),('Máximo',self.high)]:
            ttk.Label(limits,text=label).pack(side='left',padx=3)
            ttk.Entry(limits,textvariable=var,width=12).pack(side='left')
        ttk.Button(limits,text='Aplicar limites',command=self.apply_limits).pack(side='left',padx=5)
        ttk.Button(limits,text='Remover limites',command=self.clear_limits).pack(side='left')
        self.summary=ttk.Label(self,text='Nenhuma série selecionada',wraplength=700); self.summary.pack(fill='x',pady=4)
        self.canvas=tk.Canvas(self,bg='white',height=220,highlightthickness=1,highlightbackground='#b9c7d2'); self.canvas.pack(fill='both',expand=True,pady=5)
        self.canvas.bind('<Configure>',lambda e:self.draw())
        tab=ttk.Frame(self);tab.pack(fill='x')
        self.table=ttk.Treeview(tab,columns=('time','value'),show='headings',height=6)
        self.table.heading('time',text='Data / hora UTC');self.table.heading('value',text='Valor na unidade da série')
        scroll=ttk.Scrollbar(tab,command=self.table.yview);self.table.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');self.table.pack(fill='x')
        ttk.Label(self,textvariable=self.status,wraplength=700).pack(fill='x',pady=5)
    def choose(self):
        path=filedialog.askopenfilename(parent=self.winfo_toplevel(),filetypes=[('CSV','*.csv'),('Todos','*')])
        if path:self.load(path)
    def load(self,path):
        # Fail closed: a malformed replacement never leaves old readings displayed.
        self.groups={};self.limits={};self.source=None;self.refresh()
        try:
            groups=read_samples(path)
            # Validate summaries of both declared origins before presenting results.
            for origin in (False,True):summarize(groups,synthetic=origin)
        except (OSError,ValueError,OverflowError,csv.Error):
            self.status.set('CSV inválido ou ilegível. Nenhum dado carregado.');return False
        self.groups=groups;self.source=path;self.refresh();return True
    def selected(self):
        i=self.series.current()
        return self.keys[i] if 0<=i<len(self.keys) else None
    def refresh(self):
        self.keys=sorted(k for k in self.groups if k[4]==self.origin.get())
        self.series.configure(values=[' | '.join(k[:4]) for k in self.keys]);self.series.set('')
        if self.keys:self.series.current(0)
        self.show_series()
        self.status.set(f'{len(self.keys)} séries da origem selecionada. Limites locais e manuais; não constituem diagnóstico.')
    def show_series(self):
        key=self.selected();self.table.delete(*self.table.get_children());self.low.set('');self.high.set('')
        if key is None:
            self.summary.configure(text='Nenhuma série da origem selecionada.');self.draw();return
        bounds=self.limits.get(key)
        if bounds:self.low.set(str(bounds[0]));self.high.set(str(bounds[1]))
        r=summarize({key:self.groups[key]},synthetic=key[4],limits={key[2:4]:bounds} if bounds else {})[0]
        state={'no_limit':'Sem limite','outside_limit':'Fora do limite manual','within_limit':'Dentro do limite manual'}[r['status']]
        rate=r['change_per_day']; rate_text='indisponível' if rate is None else f'{rate:.6g} {key[3]}/dia'
        self.summary.configure(text=f"{r['samples']} amostras  |  Última: {r['last_value']:.6g} {key[3]}  |  Variação/dia: {rate_text}  |  {state}")
        for date,value in self.groups[key][-1000:]:self.table.insert('','end',values=(date,f'{value:.9g}'))
        self.draw()
    def apply_limits(self):
        key=self.selected()
        if key is None:return False
        try:
            bounds=(float(self.low.get()),float(self.high.get()))
            summarize({key:self.groups[key]},synthetic=key[4],limits={key[2:4]:bounds})
        except (ValueError,OverflowError):self.status.set('Limites inválidos. Limites anteriores preservados.');return False
        self.limits[key]=bounds;self.show_series();self.status.set('Limites manuais aplicados somente à série selecionada.');return True
    def clear_limits(self):
        self.limits.pop(self.selected(),None);self.show_series();self.status.set('Limites removidos da série selecionada.')
    def draw(self):
        c=self.canvas;c.delete('all');key=self.selected()
        if key is None:return
        rows=self.groups[key];w=c.winfo_width();h=c.winfo_height()
        if w<130 or h<80:return
        l,t,r,b=70,22,w-15,h-30
        values=[v for _,v in rows];bounds=self.limits.get(key);ext=values+list(bounds or ())
        lo,hi=min(ext),max(ext); span=hi-lo
        def y(v):return (t+b)/2 if not span else b-(v-lo)/span*(b-t)
        start=datetime.fromisoformat(rows[0][0]);duration=(datetime.fromisoformat(rows[-1][0])-start).total_seconds()
        def x(date):return l if not duration else l+(datetime.fromisoformat(date)-start).total_seconds()/duration*(r-l)
        c.create_line(l,t,l,b,r,b,fill='#637688');c.create_text(5,8,anchor='nw',text=key[3],fill='#18344e')
        for v in (lo,hi) if span else (lo,):c.create_text(l-5,y(v),anchor='e',text=f'{v:.5g}',fill='#18344e')
        for v in bounds or ():c.create_line(l,y(v),r,y(v),fill='#b45309',dash=(4,3),tags='limit')
        # For dense series, preserve min/max for each horizontal pixel bucket.
        bins={}
        for date,v in rows:
            px=int(x(date)); old=bins.get(px);bins[px]=(v,v) if old is None else (min(old[0],v),max(old[1],v))
        prev=None
        for px,(minimum,maximum) in sorted(bins.items()):
            a,z=y(minimum),y(maximum);mid=(a+z)/2
            if prev:c.create_line(prev[0],prev[1],px,mid,fill='#3678bb',tags='trend')
            c.create_line(px,a,px,z if z!=a else a+1,fill='#3678bb',width=2,tags='trend');prev=(px,mid)
        c.create_text(l,b+8,text=rows[0][0][:10],anchor='nw');c.create_text(r,b+8,text=rows[-1][0][:10],anchor='ne')
