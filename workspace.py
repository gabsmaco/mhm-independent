"""Optional read-only desktop workspace. Existing importer remains unchanged."""
import argparse, csv, io, math, sqlite3, tempfile, tkinter as tk
from contextlib import closing
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
import numpy as np
from history import history
from spectrum_lab import spectrum, amplitude_label
from mhm import ingest
from impact_envelope_lab import envelope_analysis, impact_spectrum
from plot_navigation import zoom_indices, nearest_visible_bin, frequency_markers, cursor_markers

SPECTRAL_KEYS = ('Espectro FFT', 'Espectro de envelope', 'Espectro de impactos')
MARKER_COLORS = {'1X':'#b45309', 'FTF':'#0e7490', 'BPFO':'#15803d', 'BPFI':'#be185d', 'BSF':'#7c3aed'}


def read_measurement(db, record_id, synthetic):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro', uri=True)) as c:
        row=c.execute('SELECT fs,waveform FROM measurements WHERE id=? AND synthetic=?',(record_id,int(synthetic))).fetchone()
    if row is None: raise ValueError('Medição não encontrada nesta origem')
    fs,raw=row
    y=np.array([float(r['value']) for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))])
    return fs,y


class Workspace(ttk.Frame):
    def __init__(self, root, db=None, synthetic=True):
        super().__init__(root); self.pack(fill='both',expand=True)
        self.db=db; self.synthetic=tk.BooleanVar(value=synthetic); self.kind=tk.StringVar(value='hann')
        self.rows=[]; self.ids={}; self.series={}; self.selected=None
        self.views={}; self.cursors={}; self.markers=[]; self.cursor_overlays=[]; self.last_spectral_cursor=None
        self.lab_status=tk.StringVar(value="Selecione uma medição e informe os parâmetros.")
        self.cursor_status=tk.StringVar(value="Clique em um gráfico para ler uma amostra ou bin.")
        root.title('MHM independente | Área de análise'); root.geometry('1100x790'); root.minsize(780,650)
        tk.Label(self,text='  MHM independente   /   Área de análise',bg='#18344e',fg='white',font=('TkDefaultFont',16,'bold'),anchor='w',pady=11).pack(fill='x')
        bar=ttk.Frame(self,padding=6); bar.pack(fill='x')
        ttk.Button(bar,text='Abrir banco',command=self.open_db).pack(side='left',padx=3)
        ttk.Button(bar,text='Atualizar',command=self.reload).pack(side='left',padx=3)
        ttk.Checkbutton(bar,text='Dados sintéticos',variable=self.synthetic,command=self.reload).pack(side='left',padx=10)
        ttk.Label(bar,text='Janela FFT:').pack(side='left',padx=(12,3))
        combo=ttk.Combobox(bar,textvariable=self.kind,values=('rectangular','hann','hamming','flattop'),state='readonly',width=14); combo.pack(side='left'); combo.bind('<<ComboboxSelected>>',lambda e:self.select())
        self.status=tk.StringVar(value='Abra um banco SQLite existente.'); tk.Label(self,textvariable=self.status,bg='#18344e',fg='white',anchor='w',padx=10,pady=6).pack(side='bottom',fill='x')
        pane=ttk.Panedwindow(self,orient='horizontal'); pane.pack(fill='both',expand=True,padx=8,pady=5)
        left=ttk.Frame(pane,padding=5); right=ttk.Frame(pane,padding=5); pane.add(left,weight=1); pane.add(right,weight=4)
        ttk.Label(left,text='Hierarquia de ativos',font=('TkDefaultFont',12,'bold')).pack(anchor='w',pady=5)
        self.tree=ttk.Treeview(left,show='tree',selectmode='browse'); self.tree.pack(fill='both',expand=True); self.tree.bind('<<TreeviewSelect>>',lambda e:self.select())
        self.heading=ttk.Label(right,text='Selecione uma medição',font=('TkDefaultFont',13,'bold')); self.heading.pack(anchor='w',pady=5)
        metrics=ttk.Frame(right); metrics.pack(fill='x',pady=6); self.metrics=[]
        for title in ('RMS total','Pico a pico','Dominante (hist.)','Amostras'):
            cell=tk.Frame(metrics,bg='#e4edf5',padx=12,pady=8); cell.pack(side='left',fill='x',expand=True,padx=2)
            tk.Label(cell,text=title,bg='#e4edf5',fg='#38516b').pack(anchor='w'); v=tk.Label(cell,text='—',bg='#e4edf5',fg='#173650',font=('TkDefaultFont',13,'bold')); v.pack(anchor='w'); self.metrics.append(v)
        tools=ttk.Frame(right); tools.pack(fill='x')
        ttk.Button(tools,text='Restaurar zoom',command=self.reset_zoom).pack(side='left',padx=2)
        ttk.Button(tools,text='Marcadores mecânicos',command=self.toggle_markers).pack(side='left',padx=2)
        ttk.Button(tools,text='Bandas laterais',command=self.toggle_sidebands).pack(side='left',padx=2)
        ttk.Label(tools,text='Roda: zoom | clique: cursor').pack(side='left',padx=6)
        self.marker_panel=ttk.Frame(right,padding=3)
        self.marker_params={}
        for i,(label,initial) in enumerate((('RPM',''),('Elementos',''),('d',''),('D',''),('Ângulo °','0'),('Harmônicos','3'))):
            ttk.Label(self.marker_panel,text=label).grid(row=0,column=i,sticky='w',padx=2)
            v=tk.StringVar(value=initial); self.marker_params[label]=v
            ttk.Entry(self.marker_panel,textvariable=v,width=8).grid(row=1,column=i,padx=2,sticky='w')
            v.trace_add('write',lambda *_:self.clear_markers())
        ttk.Button(self.marker_panel,text='Aplicar',command=self.apply_markers).grid(row=1,column=6,padx=3)
        self.marker_status=tk.StringVar(value='RPM manual; geometria opcional (d e D na mesma unidade).')
        ttk.Label(self.marker_panel,textvariable=self.marker_status,wraplength=670).grid(row=2,column=0,columnspan=7,sticky='w')
        self.marker_visible=False
        self.side_panel=ttk.Frame(right,padding=3); self.side_visible=False; self.side_params={}
        for i,(label,initial) in enumerate((('Portadora Hz',''),('Espaçamento Hz',''),('Bandas por lado','2'),('Harmônicos','3'))):
            ttk.Label(self.side_panel,text=label).grid(row=0,column=i,sticky='w',padx=2)
            v=tk.StringVar(value=initial); self.side_params[label]=v
            ttk.Entry(self.side_panel,textvariable=v,width=12).grid(row=1,column=i,sticky='w',padx=2)
            v.trace_add('write',lambda *_:self.clear_sidebands())
        ttk.Button(self.side_panel,text='Usar cursor',command=self.use_carrier_cursor).grid(row=1,column=4,padx=2)
        ttk.Button(self.side_panel,text='Aplicar',command=self.apply_sidebands).grid(row=1,column=5,padx=2)
        self.side_status=tk.StringVar(value='Portadora e espaçamento manuais; bandas teóricas.')
        ttk.Label(self.side_panel,textvariable=self.side_status,wraplength=650).grid(row=2,column=0,columnspan=6,sticky='w')
        self.cursor_label=ttk.Label(right,textvariable=self.cursor_status); self.cursor_label.pack(anchor="w")
        tabs=ttk.Notebook(right); tabs.pack(fill='both',expand=True); self.canvases={}
        for title in ('Visão geral','Espectro FFT','Forma de onda','Tendência'):
            page=ttk.Frame(tabs); tabs.add(page,text=title)
            keys=('Espectro FFT','Forma de onda','Tendência') if title=='Visão geral' else (title,)
            for key in keys:
                c=tk.Canvas(page,bg='white',highlightthickness=1,highlightbackground='#ccd6e0',height=100); c.pack(fill='both',expand=True,pady=3)
                self.register_canvas(c,key)
        page=ttk.Frame(tabs,padding=4); tabs.add(page,text='Envelope / impactos')
        self.lab_page=page; self.tabs=tabs
        controls=ttk.Frame(page); controls.pack(fill='x')
        self.lab_params={}
        for col,(label,initial) in enumerate((('Faixa baixa (Hz)',''),('Faixa alta (Hz)',''),('FIR (coef.)','101'),('Bloco (amostras)','8'))):
            ttk.Label(controls,text=label).grid(row=0,column=col,sticky='w',padx=3)
            var=tk.StringVar(value=initial); self.lab_params[label]=var
            ttk.Entry(controls,textvariable=var,width=13).grid(row=1,column=col,padx=3,sticky='w')
            var.trace_add('write',lambda *_:self.clear_lab())
        ttk.Button(controls,text='Calcular',command=self.run_lab).grid(row=1,column=4,padx=5)
        ttk.Label(page,textvariable=self.lab_status,wraplength=650).pack(anchor='w',pady=3)
        for key in ('Envelope','Espectro de envelope','Espectro de impactos'):
            c=tk.Canvas(page,bg='white',highlightthickness=1,highlightbackground='#ccd6e0',height=55); c.pack(fill='both',expand=True,pady=2); self.register_canvas(c,key)
        if db: self.reload()
    def register_canvas(self,c,key):
        self.canvases.setdefault(key,[]).append(c)
        c.bind('<Configure>',lambda e,k=key:self.draw(k))
        c.bind('<Button-1>',lambda e,k=key:self.read_cursor(k,e))
        c.bind('<MouseWheel>',lambda e,k=key:self.wheel_zoom(k,e))
        c.bind('<Button-4>',lambda e,k=key:self.wheel_zoom(k,e))
        c.bind('<Button-5>',lambda e,k=key:self.wheel_zoom(k,e))
        c.bind('<Button-3>',lambda e,k=key:self.reset_zoom(k))
    def toggle_markers(self):
        self.marker_visible=not self.marker_visible
        if self.marker_visible: self.marker_panel.pack(fill='x',before=self.cursor_label)
        else: self.marker_panel.pack_forget()
    def toggle_sidebands(self):
        self.side_visible=not self.side_visible
        if self.side_visible: self.side_panel.pack(fill='x',before=self.cursor_label)
        else: self.side_panel.pack_forget()
    def clear_sidebands(self):
        self.cursor_overlays=[]
        self.side_status.set('Portadora e espaçamento manuais; bandas teóricas.')
        for key in SPECTRAL_KEYS: self.draw(key)
    def use_carrier_cursor(self):
        key=self.last_spectral_cursor
        if key not in self.series or key not in self.cursors:
            self.side_status.set('Clique primeiro em um bin de um espectro.'); return
        f=float(self.series[key][0][self.cursors[key]])
        if f<=0:
            self.side_status.set('Selecione uma frequência positiva, não DC.'); return
        self.side_params['Portadora Hz'].set(str(f))
        self.side_status.set('Portadora copiada do bin; informe espaçamento e aplique.')
    def apply_sidebands(self):
        self.clear_sidebands()
        if self.selected is None:
            self.side_status.set('Selecione uma medição.'); return
        try:
            p={k:v.get() for k,v in self.side_params.items()}
            self.cursor_overlays=cursor_markers(p['Portadora Hz'],p['Espaçamento Hz'],p['Bandas por lado'],p['Harmônicos'])
            self.side_status.set('Portadora, harmônicos e bandas teóricas | apenas linhas na faixa | não diagnóstico.')
        except (ValueError,ArithmeticError):
            self.side_status.set('Parâmetros inválidos: frequências positivas; 0–10 bandas e 1–10 harmônicos.')
        for key in SPECTRAL_KEYS: self.draw(key)
    def clear_markers(self):
        self.markers=[]
        self.marker_status.set('RPM manual; geometria opcional (d e D na mesma unidade).')
        for key in SPECTRAL_KEYS: self.draw(key)
    def apply_markers(self):
        self.clear_markers()
        if self.selected is None:
            self.marker_status.set('Selecione uma medição.'); return
        try:
            p={k:v.get() for k,v in self.marker_params.items()}
            self.markers=frequency_markers(p['RPM'],p['Harmônicos'],p['Elementos'],p['d'],p['D'],p['Ângulo °'])
            self.marker_status.set('Frequências teóricas (não diagnóstico) | rotação e geometria manuais | apenas linhas dentro da faixa.')
        except (ValueError,ArithmeticError): self.marker_status.set('Parâmetros inválidos: RPM > 0, 1–10 harmônicos; geometria completa ou vazia.')
        for key in SPECTRAL_KEYS: self.draw(key)
    def bounds(self,key):
        return self.views.get(key,(0,len(self.series[key][0])-1))
    def reset_zoom(self,key=None):
        if key is None: self.views.clear()
        else: self.views.pop(key,None)
        for k in (self.canvases if key is None else [key]): self.draw(k)
    def wheel_zoom(self,key,event):
        if key not in self.series: return
        c=event.widget; l,r=86,c.winfo_width()-18; t,b=40,c.winfo_height()-26
        if not (l<=event.x<=r and t<=event.y<=b and r>l): return
        delta=getattr(event,'delta',0); num=getattr(event,'num',0)
        if num not in (4,5) and not delta: return
        factor=.5 if num==4 or (num!=5 and delta>0) else 2.
        self.views[key]=zoom_indices(self.series[key][0],self.bounds(key),(event.x-l)/(r-l),factor)
        self.draw(key)
        return 'break'
    def clear_lab(self):
        if self.last_spectral_cursor in ('Espectro de envelope','Espectro de impactos'): self.last_spectral_cursor=None
        self.clear_sidebands()
        for k in ('Envelope','Espectro de envelope','Espectro de impactos'):
            self.series.pop(k,None); self.views.pop(k,None); self.cursors.pop(k,None); self.draw(k)
        self.lab_status.set('Informe faixa, FIR ímpar e bloco. Calcule após cada alteração.')
        self.cursor_status.set('Clique em um gráfico para ler uma amostra ou bin.')
    def run_lab(self):
        self.clear_lab()
        if self.selected is None:
            self.lab_status.set('Selecione uma medição.'); return
        try:
            r=next(v for v in self.rows if v['id']==self.selected)
            fs,y=read_measurement(self.db,self.selected,self.synthetic.get())
            lo,hi=(float(self.lab_params[k].get()) for k in ('Faixa baixa (Hz)','Faixa alta (Hz)'))
            taps,block=(int(self.lab_params[k].get()) for k in ('FIR (coef.)','Bloco (amostras)'))
            # Bound synchronous DSP work to keep the desktop usable.
            if len(y)>262144 or taps>1023: raise ValueError('limite de análise: 262144 amostras e 1023 coeficientes')
            env=envelope_analysis(y,fs,[lo,hi],taps=taps,window=self.kind.get())
            imp=impact_spectrum(env['filtered'],fs,block,tail='drop',window=self.kind.get())
            u=r['unit']; self.series.update({
                'Envelope':(np.arange(len(y))/fs,env['envelope'],'s',u),
                'Espectro de envelope':(env['frequency_hz'],env['amplitude_peak'],'Hz',u+' pico'),
                'Espectro de impactos':(imp['frequency_hz'],imp['amplitude_peak'],'Hz',u+' pico')})
            self.lab_status.set(f"Experimental | Fs {fs:g} Hz | faixa {lo:g}–{hi:g} Hz | impacto Nyquist {imp['block_rate_hz']/2:g} Hz | descartadas {imp['discarded_samples']} amostras. Não é PeakVue; bordas/aliasing possíveis.")
            for key in ('Envelope','Espectro de envelope','Espectro de impactos'): self.draw(key)
        except (ValueError,ArithmeticError,sqlite3.Error,OSError,TypeError,KeyError,StopIteration):
            self.clear_lab(); self.lab_status.set('Análise recusada: verifique faixa (0 < baixa < alta < Fs/2), FIR ímpar, comprimento e bloco; mínimo 4 blocos, máximo 262144 amostras e 1023 coeficientes.')
    def read_cursor(self,key,event):
        if key not in self.series: return
        c=event.widget; l,r=86,c.winfo_width()-18; t,b=40,c.winfo_height()-26
        if not (l<=event.x<=r and t<=event.y<=b and r>l): return
        x,y,xunit,yunit=self.series[key]; i=nearest_visible_bin(x,self.bounds(key),(event.x-l)/(r-l))
        self.cursors[key]=i
        if key in SPECTRAL_KEYS: self.last_spectral_cursor=key
        self.cursor_status.set(f'{key}: {x[i]:.6g} {xunit} | {y[i]:.6g} {yunit} (amostra/bin)')
        self.draw(key)
    def open_db(self):
        p=filedialog.askopenfilename(filetypes=[('SQLite','*.sqlite *.db'),('Todos','*')]);
        if p: self.db=p; self.reload()
    def reload(self):
        self.tree.delete(*self.tree.get_children()); self.ids={}; self.rows=[]; self.series={}; self.selected=None; self.clear()
        if not self.db: return
        try:
            self.rows=history(self.db,synthetic=self.synthetic.get())
        except (sqlite3.Error,ValueError,OSError) as e:
            self.status.set('Banco não disponível ou sem tabela de medições.'); return
        groups={}
        for r in self.rows:
            parent=''
            for label in (r['asset'],r['point'],r['unit']):
                k=(parent,label)
                if k not in groups: groups[k]=self.tree.insert(parent,'end',text=label,open=True)
                parent=groups[k]
            item=self.tree.insert(parent,'end',text=r['timestamp']); self.ids[item]=r
        self.status.set(('DADOS SINTÉTICOS' if self.synthetic.get() else 'ORIGEM DECLARADA — NÃO VERIFICADA')+' | Banco somente leitura | '+str(len(self.rows))+' medições')
        if self.ids:
            item=next(reversed(self.ids)); self.tree.selection_set(item); self.tree.see(item); self.select()
    def clear(self):
        self.series={}; self.selected=None; self.views.clear(); self.cursors.clear(); self.last_spectral_cursor=None; self.clear_markers(); self.clear_lab(); self.heading.config(text='Selecione uma medição')
        for v in self.metrics: v.config(text='—')
        for key in self.canvases: self.draw(key)
    def select(self):
        sel=self.tree.selection(); r=self.ids.get(sel[0]) if sel else None
        if not r: self.clear(); return
        self.views.clear(); self.cursors.clear(); self.last_spectral_cursor=None; self.clear_markers(); self.clear_lab()
        try:
            fs,y=read_measurement(self.db,r['id'],self.synthetic.get()); f,a,_=spectrum(y,fs,self.kind.get())
            h=[v['rms'] for v in self.rows if (v['asset'],v['point'],v['unit'])==(r['asset'],r['point'],r['unit'])]
            self.series={'Espectro FFT':(f,a,'Hz',r['unit']+' pico'),'Forma de onda':(np.arange(len(y))/fs,y,'s',r['unit']),'Tendência':(np.arange(1,len(h)+1),np.asarray(h),'Registro',r['unit']+' RMS')}
            self.selected=r['id']; self.heading.config(text=r['asset']+' / '+r['point']+' / '+r['unit']+'  |  Espectro: '+amplitude_label(self.kind.get(),r['unit'])+'  |  RMS, pico a pico e dominante: valores gravados (FFT retangular)')
            for v,t in zip(self.metrics,[f"{r['rms']:.5g}",f"{r['peak_to_peak']:.5g}",('—' if r['dominant_hz'] is None else f"{r['dominant_hz']:.5g} Hz"),str(len(y))]): v.config(text=t)
            for key in self.canvases: self.draw(key)
        except (ValueError,sqlite3.Error,OSError,ArithmeticError,KeyError,TypeError): self.clear(); self.status.set('Medição inválida ou indisponível; nenhuma alteração efetuada.')
    def draw(self,key):
        for c in self.canvases.get(key,[]):
            c.delete('all'); w,h=c.winfo_width(),c.winfo_height(); c.create_text(12,12,text=key,anchor='nw',fill='#23425f',font=('TkDefaultFont',10,'bold'))
            if key not in self.series or w<130 or h<65: continue
            x,y,xunit,yunit=self.series[key]; a,z=self.bounds(key); x=x[a:z+1]; y=y[a:z+1]; lo,hi=float(min(y)),float(max(y)); xmin,xmax=float(x[0]),float(x[-1]); sy=hi-lo or 1.; sx=xmax-xmin or 1.; l,t,r,b=86,40,w-18,h-26
            if r<=l or b<=t or not all(math.isfinite(v) for v in (sx,sy)): continue
            for i in range(3):
                yy=t+(b-t)*i/2; c.create_line(l,yy,r,yy,fill='#e3e9ef'); c.create_text(l-6,yy,text=f'{hi-(hi-lo)*i/2:.4g}',anchor='e',fill='#526477')
            c.create_line(l,t,l,b,r,b,fill='#94a3b8'); c.create_text(l,b+4,text=f'{xmin:.4g}',anchor='nw'); c.create_text(r,b+4,text=f'{xmax:.4g} {xunit}',anchor='ne'); c.create_text(r,12,text=yunit,anchor='ne',fill='#526477')
            ids=[]
            for chunk in np.array_split(np.arange(len(y)),min(len(y),max(1,r-l))): ids.extend(sorted({int(chunk[0]),int(chunk[-1]),int(chunk[np.argmin(y[chunk])]),int(chunk[np.argmax(y[chunk])])}))
            coords=[v for i in ids for v in (l+(float(x[i])-xmin)/sx*(r-l),b-(float(y[i])-lo)/sy*(b-t))]
            if len(coords)>2: c.create_line(*coords,fill='#2267a6',width=1.3)
            else: c.create_oval(coords[0]-3,coords[1]-3,coords[0]+3,coords[1]+3,fill='#2267a6')
            if key in SPECTRAL_KEYS:
                last_label=[-1000.,-1000.]
                for label,f,family in sorted(self.markers,key=lambda m:m[1]):
                    if not xmin<=f<=xmax: continue
                    xx=l+(f-xmin)/sx*(r-l); color=MARKER_COLORS[family]
                    c.create_line(xx,t,xx,b,fill=color,dash=(3,3),tags='fault_marker')
                    for tier in range(2):
                        if xx-last_label[tier]>=68 and xx+62<=r:
                            c.create_text(xx+2,t+2+tier*13,text=label,anchor='nw',fill=color,font=('TkDefaultFont',8),tags='fault_label'); last_label[tier]=xx; break
                # Distinct overlay tags and colors, never modify spectral samples.
                for label,f,family in self.cursor_overlays:
                    if not xmin<=f<=xmax: continue
                    xx=l+(f-xmin)/sx*(r-l); color='#6d28d9' if family=='harmonic' else '#0369a1'
                    c.create_line(xx,t,xx,b,fill=color,dash=(6,3) if family=='harmonic' else (2,4),tags=('cursor_overlay',family))
                    for tier in range(2):
                        if xx-last_label[tier]>=68 and xx+62<=r:
                            c.create_text(xx+2,t+2+tier*13,text=label,anchor='nw',fill=color,font=('TkDefaultFont',8),tags='overlay_label'); last_label[tier]=xx; break
            i=self.cursors.get(key)
            if i is not None and a<=i<=z:
                xx=l+(float(x[i-a])-xmin)/sx*(r-l)
                c.create_line(xx,t,xx,b,fill='#b45309',dash=(4,2),tags='cursor')


def main():
    p=argparse.ArgumentParser(); p.add_argument('--db'); p.add_argument('--declared-real',action='store_true'); p.add_argument('--demo',action='store_true'); a=p.parse_args()
    if a.demo and (a.db or a.declared_real): p.error('--demo é exclusivamente sintético')
    temp=None
    if a.demo:
        temp=tempfile.TemporaryDirectory(); a.db=str(Path(temp.name)/'demo.sqlite'); src=Path(__file__).with_name('amostra_sintetica.csv')
        ingest(a.db,src,'Motor DEMO','Mancal H',1024,'mm/s','2026-11-27T00:00:00Z',True)
    root=tk.Tk(); Workspace(root,a.db,not a.declared_real)
    try: root.mainloop()
    finally:
        if temp: temp.cleanup()
if __name__=='__main__': main()
