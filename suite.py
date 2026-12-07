"""Central de operações local: catálogo honesto e atalhos para ferramentas existentes."""
import argparse
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from diagnostics import VERSION
import app
from workspace import Workspace
from wfv_preview import Preview
from oil_workspace import OilWorkspace
from report_workspace import ReportWorkspace

# Nome, estado, ferramenta, descrição. Não implica equivalência ao produto original.
MODULES = (
    ('Transferência','Standalone Data Transfer','Parcial','importer','Importação de CSV neutro e pacotes ZIP; sem transferência física.'),
    ('Transferência','Analyzer Data Transfer','Parcial','importer','Recebimento local de arquivos neutros; protocolo CSI ainda experimental.'),
    ('Análise','Vibration Analysis','Experimental','analysis','FFT, tendência, forma de onda, zoom e cursores.'),
    ('Análise','Diagnostic Plotting','Experimental','analysis','Gráficos e marcadores teóricos de frequências mecânicas.'),
    ('Análise','Análise de envelope e impactos','Experimental','analysis','Envelope e impactos independentes; não é PeakVue homologado.'),
    ('Análise','PeakVue','Pendente',None,'Algoritmo original não homologado; alternativa independente disponível acima.'),
    ('Análise','Exception Analysis','Pendente',None,'Análise de exceções dedicada ainda não integrada.'),
    ('Análise','Nspectr','Pendente',None,'Módulo dedicado ainda não implementado.'),
    ('Análise','AutoStat','Pendente',None,'Laboratório estatístico separado; módulo dedicado pendente.'),
    ('Banco e rotas','Database Setup','Parcial','importer','SQLite local; leitura e importação RBM nativa pendentes.'),
    ('Banco e rotas','Route Management','Parcial','importer','Importar, consultar, revisar e exportar rotas neutras.'),
    ('Banco e rotas','Database Utility','Parcial','importer','Backup SQLite e auditoria local.'),
    ('Banco e rotas','RBMwizard','Pendente',None,'Assistente de configuração dedicado pendente.'),
    ('Banco e rotas','Data Locker','Pendente',None,'Armazenamento especializado ainda não homologado.'),
    ('Banco e rotas','Network Administration','Pendente',None,'Administração de rede não implementada.'),
    ('Relatórios','RBMview','Parcial','importer','Painel HTML local; não é leitor RBM nativo.'),
    ('Relatórios','Reporting','Parcial','report','Relatórios técnicos HTML/JSON de vibração com integridade e limites manuais; sem RPT nativo.'),
    ('Especializados','MotorView','Pendente',None,'Módulo especializado ainda não integrado.'),
    ('Especializados','OilView','Experimental','oil','Histórico independente de óleo via CSV neutro; sem compatibilidade OilView nativa.'),
    ('Especializados','Infrared Analysis','Pendente',None,'Módulo especializado ainda não integrado.'),
    ('Especializados','CSI Online','Pendente',None,'Sem conexão física homologada.'),
    ('Especializados','Ultrassom','Pendente',None,'Módulo especializado ainda não integrado.'),
    ('Especializados','Balanceamento / alinhamento','Pendente',None,'Módulo especializado ainda não integrado.'),
    ('Suporte','Portal de suporte','Separado','support','Protótipo local independente, sem publicação ou autenticação administrativa web.'),
)

class Suite(ttk.Frame):
    def __init__(self, root, db=None, synthetic=True):
        super().__init__(root, padding=12); self.pack(fill='both',expand=True)
        self.root=root; self.db=tk.StringVar(root,value=str(db or Path.home()/'mhm.sqlite')); self.synthetic=tk.BooleanVar(root,value=synthetic)
        self.children_windows={}; self.status=tk.StringVar(root,value='Selecione um módulo. Nenhum dispositivo será conectado.')
        root.title('MHM independente | Central de operações'); root.geometry('1050x690'); root.minsize(780,530)
        menu=tk.Menu(root); root.config(menu=menu)
        for name, entries in [('Arquivo',[('Selecionar banco',self.choose),('Sair',root.destroy)]),('Análise',[('Área de análise',lambda:self.open_tool('analysis')),('Análise de óleo',lambda:self.open_tool('oil')),('Inspecionar WFV (não calibrado)',lambda:self.open_tool('wfv'))]),('Banco e rotas',[('Importador / rotas / manutenção',lambda:self.open_tool('importer'))]),('Relatórios',[('Relatório técnico',lambda:self.open_tool('report'))]),('Ajuda',[('Portal de suporte',lambda:self.open_tool('support'))])]:
            sub=tk.Menu(menu,tearoff=False)
            for title,action in entries: sub.add_command(label=title,command=action)
            menu.add_cascade(label=name,menu=sub)
        tk.Label(self,text='  MHM independente   /   Central de operações',bg='#18344e',fg='white',font=('TkDefaultFont',18,'bold'),anchor='w',pady=12).pack(fill='x')
        bar=ttk.Frame(self,padding=6); bar.pack(fill='x')
        ttk.Button(bar,text='Importar / transferir',command=lambda:self.open_tool('importer')).pack(side='left',padx=3)
        ttk.Button(bar,text='Analisar vibração',command=lambda:self.open_tool('analysis')).pack(side='left',padx=3)
        ttk.Button(bar,text='Suporte',command=lambda:self.open_tool('support')).pack(side='left',padx=3)
        ctx=ttk.LabelFrame(self,text='Contexto inicial das ferramentas',padding=8); ctx.pack(fill='x',pady=5); ctx.columnconfigure(0,weight=1)
        ttk.Entry(ctx,textvariable=self.db,state='readonly').grid(row=0,column=0,sticky='ew'); ttk.Button(ctx,text='Selecionar banco',command=self.choose).grid(row=0,column=1,padx=6)
        ttk.Checkbutton(ctx,text='Dados sintéticos',variable=self.synthetic).grid(row=0,column=2)
        ttk.Label(ctx,text='Cada janela recebe este contexto ao abrir; alterações dentro das ferramentas são locais.').grid(row=1,column=0,columnspan=3,sticky='w',pady=(4,0))
        pane=ttk.Panedwindow(self,orient='horizontal'); pane.pack(fill='both',expand=True,pady=6)
        left=ttk.Frame(pane); right=ttk.Frame(pane,padding=12); pane.add(left,weight=3); pane.add(right,weight=2)
        self.tree=ttk.Treeview(left,columns=('status',),show='tree headings',selectmode='browse'); self.tree.heading('#0',text='Módulos'); self.tree.heading('status',text='Estado'); self.tree.column('#0',width=260); self.tree.column('status',width=110,stretch=False)
        scroll=ttk.Scrollbar(left,command=self.tree.yview); self.tree.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); self.tree.pack(fill='both',expand=True)
        groups={}
        for i,(group,name,state,tool,description) in enumerate(MODULES):
            if group not in groups: groups[group]=self.tree.insert('','end',text=group,open=True)
            self.tree.insert(groups[group],'end',iid='m'+str(i),text=name,values=(state,))
        self.detail=ttk.Label(right,text='Selecione um módulo',font=('TkDefaultFont',15,'bold'),wraplength=330); self.detail.pack(anchor='w',pady=(5,12))
        self.description=ttk.Label(right,text='Os estados representam o protótipo independente, não a equivalência com o original.',wraplength=330); self.description.pack(anchor='w',pady=6)
        self.launch=ttk.Button(right,text='Abrir ferramenta',command=self.open_selected,state='disabled'); self.launch.pack(anchor='w',pady=12)
        ttk.Separator(right).pack(fill='x',pady=8)
        ttk.Label(right,text='Ambiente local • sem homologação CSI/Windows\nPortal separado • sem publicação',wraplength=330).pack(anchor='w')
        self.tree.bind('<<TreeviewSelect>>',lambda e:self.refresh()); self.tree.bind('<Double-1>',lambda e:self.open_selected())
        tk.Label(self,textvariable=self.status,bg='#18344e',fg='white',anchor='w',padx=8,pady=6).pack(fill='x',side='bottom')
    def choose(self):
        p=filedialog.asksaveasfilename(parent=self.root,title='Selecionar banco SQLite existente ou novo',defaultextension='.sqlite',filetypes=[('SQLite','*.sqlite'),('Todos','*')],confirmoverwrite=False)
        if p: self.db.set(p); self.status.set('Contexto atualizado para as próximas janelas; nenhum banco foi alterado.')
    def selected(self):
        sel=self.tree.selection()
        if sel and sel[0].startswith('m') and sel[0][1:].isdigit():
            i=int(sel[0][1:]); return MODULES[i] if i<len(MODULES) else None
        return None
    def refresh(self):
        m=self.selected(); self.detail.config(text=m[1] if m else 'Selecione um módulo'); self.description.config(text=f'{m[2]} — {m[4]}' if m else 'Escolha um item do catálogo.'); self.launch.config(state='normal' if m and m[3] else 'disabled')
    def open_selected(self):
        m=self.selected()
        if m and m[3]: return self.open_tool(m[3])
    def open_tool(self,tool):
        if tool not in ('analysis','importer','support','wfv','oil','report'): raise ValueError('Ferramenta desconhecida')
        key=(tool,self.db.get(),self.synthetic.get()) if tool not in ('support','wfv') else (tool,)
        w=self.children_windows.get(key)
        if w is not None and w.winfo_exists(): w.deiconify(); w.lift(); return w
        w=tk.Toplevel(self.root)
        try:
            if tool=='analysis': Workspace(w,self.db.get(),self.synthetic.get())
            elif tool=='wfv': Preview(w)
            elif tool=='report': ReportWorkspace(w,self.db.get(),self.synthetic.get())
            elif tool=='oil': OilWorkspace(w,self.synthetic.get())
            elif tool=='importer': app.main(root=w,initial_db=self.db.get(),initial_synthetic=self.synthetic.get(),run_loop=False)
            else:
                w.title('Suporte separado'); w.geometry('610x220')
                ttk.Label(w,text='Portal de suporte — protótipo separado',font=('TkDefaultFont',14,'bold')).pack(pady=12)
                ttk.Label(w,text='Na pasta do projeto, execute:\npython -m portal.web --db tickets.sqlite\nAbra http://127.0.0.1:8765/ no mesmo computador.\nNão use dados reais nem exponha a porta.',justify='left').pack(padx=12)
            self.children_windows[key]=w
            def closed(event):
                if event.widget is w: self.children_windows.pop(key,None)
            w.bind('<Destroy>',closed,add='+'); self.status.set('Ferramenta aberta com o contexto selecionado.'); return w
        except Exception:
            w.destroy(); self.status.set('Não foi possível abrir a ferramenta.'); messagebox.showerror('Central','Confira o banco e as dependências.',parent=self.root)

def smoke():
    """Exercise the central and its three local tools without real data."""
    import tempfile
    from mhm import ingest
    with tempfile.TemporaryDirectory(prefix='mhm central ') as folder:
        db=Path(folder)/'demo.sqlite'
        src=Path(folder)/'wave.csv'
        src.write_text('value\n0\n1\n0\n-1\n',encoding='utf-8')
        ingest(db,src,'DEMO','H',4,'mm/s','2026-11-27T00:00:00Z',True)
        root=tk.Tk()
        try:
            ui=Suite(root,db,True)
            root.update()
            if not root.winfo_ismapped(): raise RuntimeError('Central not mapped')
            for tool in ('importer','analysis','wfv','oil','report','support'):
                window=ui.open_tool(tool)
                root.update()
                if window is None or not window.winfo_ismapped():
                    raise RuntimeError('Tool not mapped: '+tool)
                window.destroy()
        finally:
            root.destroy()


def main():
    import sys
    from acceptance import write_report, write_gui_report
    if len(sys.argv)==3 and sys.argv[1] in ('--self-test','--gui-test'):
        try:
            if sys.argv[1]=='--self-test': write_report(sys.argv[2])
            else: write_gui_report(sys.argv[2],smoke)
        except Exception:
            return 1
        return 0
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--db'); parser.add_argument('--declared-real',action='store_true'); a=parser.parse_args()
    root=tk.Tk(); Suite(root,a.db,not a.declared_real); root.mainloop()

if __name__=='__main__': raise SystemExit(main())
