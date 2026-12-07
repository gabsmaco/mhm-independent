"""Visualização local de palavras WFV: sem unidades físicas, calibração ou escrita SQLite."""
import argparse
import hashlib
import struct
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog
import numpy as np
from legacy_waveform_lab import read_bounded, counts, ttt_profile
from wfv_metadata_lab import inspect_metadata


def load_preview(path, endian, ttt=None):
    p = Path(path)
    if p.suffix.lower() != '.wfv':
        raise ValueError('Selecione um WFV')
    raw = read_bounded(p)
    words = counts(raw, endian)
    result = dict(words=words, sha256=hashlib.sha256(raw).hexdigest(),
                  endian=endian, indices=None, header_scalar=None,
                  sample_rate_hz=None, physical_unit=None, calibrated=False)
    if ttt is not None:
        t = Path(ttt)
        if t.suffix.lower() != '.ttt' or t.stem.lower() != p.stem.lower():
            raise ValueError('TTT deve ter a mesma base de nome')
        aux = read_bounded(t)
        profile = ttt_profile(aux, len(words))
        if not profile['layout_consistent']:
            raise ValueError('TTT incompatível com a hipótese estrutural')
        result['indices'] = np.frombuffer(aux, dtype='<u4', offset=8).reshape(-1,2)[:,0].astype(np.int64)
        result['header_scalar'] = struct.unpack_from('<f', aux, 4)[0]
    return result


def minmax_bins(words, start, stop, columns):
    """Return [start,end,min,max] per bucket; preserve extrema in display."""
    x = np.asarray(words)
    if x.ndim != 1 or any(type(v) is not int for v in (start,stop,columns)) or not 0 <= start < stop <= len(x) or not 1 <= columns <= 4096:
        raise ValueError('Intervalo de visualização inválido')
    edges = start + (np.arange(min(columns, stop-start)+1, dtype=np.int64)*(stop-start))//min(columns, stop-start)
    a, b = edges[:-1], edges[1:]
    return np.column_stack((a,b,np.minimum.reduceat(x[:stop],a),np.maximum.reduceat(x[:stop],a)))


class Preview(ttk.Frame):
    def __init__(self, root):
        super().__init__(root,padding=12); self.pack(fill='both',expand=True)
        root.title('MHM | WFV — visualização não calibrada'); root.geometry('960x590')
        self.path=tk.StringVar(root); self.ttt=tk.StringVar(root); self.endian=tk.StringVar(root)
        self.rbm=tk.StringVar(root); self.metadata=tk.StringVar(root,value='RBM opcional: sem verificação.')
        self.start=tk.StringVar(root,value='0'); self.stop=tk.StringVar(root,value='0')
        self.status=tk.StringVar(root,value='Selecione WFV e hipótese de ordem de bytes.')
        self.summary=tk.StringVar(root,value='Nenhum dado carregado.'); self.data=None
        ttk.Label(self,text='WFV — inspeção experimental',font=('TkDefaultFont',16,'bold')).pack(anchor='w')
        ttk.Label(self,text='Eixos: índice de palavra e inteiro bruto. Sem Hz, segundos ou unidade física. Não é medição industrial.').pack(anchor='w',pady=6)
        bar=ttk.Frame(self); bar.pack(fill='x'); bar.columnconfigure(1,weight=1)
        for i,(name,var,ext) in enumerate([('WFV',self.path,'wfv'),('TTT opcional',self.ttt,'ttt')]):
            ttk.Label(bar,text=name).grid(row=i,column=0,sticky='w'); ttk.Entry(bar,textvariable=var).grid(row=i,column=1,sticky='ew',padx=6)
            ttk.Button(bar,text='Selecionar',command=lambda v=var,e=ext:self.choose(v,e)).grid(row=i,column=2)
        ttk.Label(bar,text='Ordem de bytes').grid(row=2,column=0,sticky='w'); ttk.Combobox(bar,textvariable=self.endian,values=('little','big'),state='readonly').grid(row=2,column=1,sticky='w',padx=6)
        ttk.Button(bar,text='Carregar',command=self.load).grid(row=2,column=2)
        ttk.Label(bar,text='RBM opcional').grid(row=3,column=0,sticky='w'); ttk.Entry(bar,textvariable=self.rbm).grid(row=3,column=1,sticky='ew',padx=6)
        ttk.Button(bar,text='Selecionar',command=lambda:self.choose(self.rbm,'rbm')).grid(row=3,column=2)
        ttk.Button(bar,text='Conferir vínculo',command=self.check_metadata).grid(row=4,column=2)
        ttk.Label(self,textvariable=self.metadata,wraplength=900).pack(anchor='w')
        ttk.Label(self,textvariable=self.summary,wraplength=900).pack(anchor='w',pady=8)
        limits=ttk.Frame(self); limits.pack(fill='x')
        for label,var in [('Início',self.start),('Fim exclusivo',self.stop)]:
            ttk.Label(limits,text=label).pack(side='left'); ttk.Entry(limits,textvariable=var,width=12).pack(side='left',padx=4)
        ttk.Button(limits,text='Aplicar intervalo',command=self.draw).pack(side='left'); ttk.Button(limits,text='Tudo',command=self.reset).pack(side='left',padx=4)
        self.canvas=tk.Canvas(self,bg='white',highlightthickness=1,highlightbackground='#a1b3c0'); self.canvas.pack(fill='both',expand=True,pady=8)
        self.canvas.bind('<Configure>',lambda e:self.draw()); self.canvas.bind('<Button-1>',self.cursor)
        ttk.Label(self,textvariable=self.status,wraplength=900).pack(anchor='w')
        for v in (self.path,self.ttt,self.endian): v.trace_add('write',self.invalidate)
        self.rbm.trace_add('write',lambda *args:self.metadata.set('RBM alterado: sem verificação.'))
    def check_metadata(self):
        self.metadata.set('Sem verificação.')
        try:
            d=inspect_metadata(self.path.get(),self.rbm.get(),self.ttt.get() or None)
        except (ValueError,OSError):
            self.metadata.set('Falha na conferência estrutural. Confira os arquivos.'); return
        labels={'absent':'ausente','ambiguous':'ambíguo','unexpected_layout':'layout diferente','candidate':'candidato'}
        self.metadata.set('Vínculo RBM: '+labels[d['reference']]+' | TTT: '+('não fornecido' if d['ttt_layout_consistent'] is None else 'consistente' if d['ttt_layout_consistent'] else 'inconsistente')+' | Calibração não confirmada.')
    def invalidate(self,*args):
        self.metadata.set('Parâmetros alterados: sem verificação.')
        self.data=None; self.canvas.delete('all'); self.summary.set('Nenhum dado carregado.'); self.status.set('Parâmetros alterados. Carregue novamente.')
    def choose(self,var,ext):
        path=filedialog.askopenfilename(parent=self.winfo_toplevel(),filetypes=[(ext.upper(),'*.%s *.%s'%(ext,ext.upper())),('Todos','*')]);
        if path: var.set(path)
    def load(self):
        self.invalidate()
        try:
            self.data=load_preview(self.path.get(),self.endian.get(),self.ttt.get() or None)
        except (ValueError,OSError):
            self.status.set('Falha: confira arquivo, ordem de bytes e TTT opcional.'); return
        d=self.data; x=d['words']; n=0 if d['indices'] is None else len(d['indices'])
        self.summary.set(f'{len(x):,} palavras | mínimo {int(x.min())} | máximo {int(x.max())} | {d["endian"]} (hipótese) | TTT: {n} índices candidatos' + (f' | escalar sem unidade: {d["header_scalar"]:g}' if n else ''))
        self.reset()
    def reset(self):
        if self.data is not None:
            self.start.set('0'); self.stop.set(str(len(self.data['words']))); self.draw()
    def bounds(self):
        a,b=int(self.start.get()),int(self.stop.get());
        if not 0<=a<b<=len(self.data['words']): raise ValueError('intervalo')
        return a,b
    def draw(self):
        c=self.canvas; c.delete('all')
        if self.data is None: return
        try: a,b=self.bounds()
        except ValueError: self.status.set('Intervalo inválido.'); return
        w,h=c.winfo_width(),c.winfo_height(); left,right,top,bottom=66,w-16,18,h-38
        if right<=left or bottom<=top: return
        bins=minmax_bins(self.data['words'],a,b,min(4096,right-left)); lo=min(0,int(bins[:,2].min())); hi=max(0,int(bins[:,3].max())); span=max(1,hi-lo)
        xpos=lambda i:left+(i-a)/(b-a)*(right-left)
        ypos=lambda v:bottom-(v-lo)/span*(bottom-top)
        for value in sorted(set((lo,0,hi))):
            y=ypos(value); c.create_line(left,y,right,y,fill='#dde4ea'); c.create_text(left-5,y,text=str(value),anchor='e')
        ix=self.data['indices']
        if ix is not None:
            # At most one line per displayed pixel, even for densely packed markers.
            for px in sorted({int(xpos(int(i))) for i in ix[(ix>=a)&(ix<b)]}): c.create_line(px,top,px,bottom,fill='#dac8a0')
        for s,e,mn,mx in bins:
            x=xpos((int(s)+int(e)-1)/2); y1,y2=ypos(int(mn)),ypos(int(mx)); c.create_line(x,y1,x,max(y1+1,y2) if y1==y2 else y2,fill='#225d87')
        c.create_rectangle(left,top,right,bottom,outline='#8999aa'); c.create_text(left,bottom+12,text=str(a),anchor='w'); c.create_text(right,bottom+12,text=str(b-1),anchor='e'); c.create_text((left+right)/2,bottom+26,text='Índice de palavra (não tempo)')
        self.status.set('Clique no gráfico para consultar uma palavra bruta. Linhas douradas: índices TTT candidatos.')
    def cursor(self,event):
        if self.data is None: return
        try: a,b=self.bounds()
        except ValueError: return
        right=self.canvas.winfo_width()-16
        if not 66<=event.x<=right or right<=66 or not 18<=event.y<=self.canvas.winfo_height()-38: return
        i=min(b-1,a+int((event.x-66)/(right-66)*(b-a)))
        self.status.set(f'Índice {i} | inteiro bruto {int(self.data["words"][i])} | não calibrado')


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.parse_args()
    root=tk.Tk(); Preview(root); root.mainloop()

if __name__=='__main__': main()
