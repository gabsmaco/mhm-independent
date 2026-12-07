import tempfile, tkinter as tk, unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch
from suite import Suite, MODULES
from workspace import Workspace
from mhm import ingest

class SuiteTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'new.sqlite'
        self.root=tk.Tk(); self.addCleanup(self.root.destroy)
        self.ui=Suite(self.root,self.db); self.root.update()
    def test_catalog(self):
        self.assertEqual(len(MODULES),24)
        self.assertEqual(len({m[1] for m in MODULES}),24)
        for group,name,status,tool,desc in MODULES:
            self.assertEqual(status=='Pendente',tool is None)
    def test_no_database_created_on_start(self): self.assertFalse(self.db.exists())
    def test_pending_is_disabled(self):
        i=next(i for i,m in enumerate(MODULES) if m[1]=='PeakVue'); self.ui.tree.selection_set('m'+str(i)); self.ui.refresh()
        self.assertEqual(str(self.ui.launch.cget('state')),'disabled'); self.assertIsNone(self.ui.open_selected()); self.assertFalse(self.ui.children_windows)
    def test_group_selection(self):
        self.ui.tree.selection_set(self.ui.tree.get_children()[0]); self.ui.refresh(); self.assertIsNone(self.ui.selected()); self.assertEqual(str(self.ui.launch.cget('state')),'disabled')
    def test_importer_context(self):
        self.ui.synthetic.set(False); w=self.ui.open_tool('importer'); self.root.update()
        frame=w.winfo_children()[0]; entries=[x for x in frame.winfo_children() if isinstance(x,ttk.Entry)]; self.assertEqual(entries[0].get(),str(self.db))
        check=next(x for x in frame.winfo_children() if isinstance(x,ttk.Checkbutton)); self.assertEqual(int(w.getvar(check.cget('variable'))),0); self.assertFalse(self.db.exists())
    def test_analysis_reads_selected_database(self):
        src=Path(self.tmp.name)/'wave.csv'; src.write_text('value\n0\n1\n0\n-1\n'); i,*_=ingest(self.db,src,'DEMO','H',4,'mm/s','2026-11-27T00:00:00Z',True); before=self.db.read_bytes()
        w=self.ui.open_tool('analysis'); self.root.update(); ws=next(x for x in w.winfo_children() if isinstance(x,Workspace)); self.assertEqual(ws.selected,i); self.assertEqual(self.db.read_bytes(),before)
    def test_same_context_reuses_window(self):
        w=self.ui.open_tool('importer'); self.assertIs(self.ui.open_tool('importer'),w)
    def test_context_change_opens_distinct_window(self):
        w=self.ui.open_tool('importer'); self.ui.synthetic.set(False); self.assertIsNot(self.ui.open_tool('importer'),w)
    def test_close_and_reopen(self):
        w=self.ui.open_tool('importer'); w.destroy(); self.root.update(); self.assertFalse(self.ui.children_windows); self.assertIsNot(self.ui.open_tool('importer'),w)
    def test_support_does_not_start_server(self):
        w=self.ui.open_tool('support'); self.root.update(); self.assertIn('Suporte',w.title()); self.assertFalse(self.db.exists()); self.assertIs(self.ui.open_tool('support'),w)
    def test_select_database_cancel(self):
        with patch('suite.filedialog.asksaveasfilename',return_value=''): self.ui.choose()
        self.assertEqual(self.ui.db.get(),str(self.db)); self.assertFalse(self.db.exists())
    def test_select_database_no_write(self):
        new=self.db.with_name('other.sqlite')
        with patch('suite.filedialog.asksaveasfilename',return_value=str(new)): self.ui.choose()
        self.assertEqual(self.ui.db.get(),str(new)); self.assertFalse(new.exists())
    def test_unknown_tool_rejected(self):
        with self.assertRaises(ValueError): self.ui.open_tool('unknown')
