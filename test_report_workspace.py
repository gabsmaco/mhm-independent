import json,sqlite3,tempfile,tkinter as tk,unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import closing
from mhm import ingest
from report_workspace import ReportWorkspace,list_series
from suite import Suite,MODULES

class ReportWorkspaceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.path=Path(tmp.name);self.db=self.path/'db.sqlite';self.src=self.path/'wave.csv';self.src.write_text('value\n0\n2\n0\n-2\n')
        for unit,synthetic in [('mm/s',True),('g',True),('mm/s',False)]:ingest(self.db,self.src,'A','H',4,unit,'2026-11-27T00:00:00Z',synthetic)
        self.root=tk.Tk();self.addCleanup(self.root.destroy);self.ui=ReportWorkspace(self.root,self.db);self.root.update()
    def test_series_split(self):
        self.assertEqual(len(self.ui.keys),2);self.ui.origin.set('declared-real');self.ui.refresh();self.assertEqual(self.ui.keys,[('A','H','mm/s')]);self.assertTrue(self.ui.preview())
    def test_preview_readonly(self):
        before=self.db.read_bytes();self.assertTrue(self.ui.preview());self.assertEqual(len(self.ui.table.get_children()),1);self.assertEqual(before,self.db.read_bytes())
    def test_limits(self):
        self.ui.warning.set('1');self.ui.danger.set('2');self.assertTrue(self.ui.preview());self.assertIn('ATENCAO',self.ui.table.item(self.ui.table.get_children()[0],'values'))
    def test_invalid_clears(self):
        self.ui.preview();self.ui.warning.set('1');self.assertFalse(self.ui.preview());self.assertFalse(self.ui.table.get_children())
    def test_export_json(self):
        p=self.path/'r.json';self.assertTrue(self.ui.save(p,'json'));r=json.loads(p.read_text());self.assertEqual(r['origin'],'synthetic');self.assertEqual(len(r['rows']),1);before=p.read_bytes();self.assertFalse(self.ui.save(p,'json'));self.assertEqual(before,p.read_bytes())
    def test_export_html(self):
        p=self.path/'r.html';self.assertTrue(self.ui.save(p,'html'));self.assertIn('Relatório técnico',p.read_text())
    def test_tamper_after_preview(self):
        self.assertTrue(self.ui.preview());p=self.path/'r.json'
        with closing(sqlite3.connect(self.db)) as c,c:c.execute("UPDATE measurements SET metrics='{}'")
        self.assertFalse(self.ui.save(p,'json'));self.assertFalse(p.exists());self.assertFalse(self.ui.table.get_children())
    def test_missing_db(self):
        p=self.path/'missing.sqlite';w=tk.Toplevel(self.root);ui=ReportWorkspace(w,p);self.assertFalse(p.exists());self.assertFalse(ui.preview());self.assertFalse(ui.keys)
    def test_cancel(self):
        with patch('report_workspace.filedialog.asksaveasfilename',return_value=''):self.assertFalse(self.ui.choose_export('json'))
    def test_real_confirmation(self):
        self.ui.origin.set('declared-real');self.ui.refresh()
        with patch('report_workspace.messagebox.askyesno',return_value=False),patch('report_workspace.filedialog.asksaveasfilename') as dlg:self.assertFalse(self.ui.choose_export('json'));dlg.assert_not_called()
    def test_central(self):
        root=tk.Toplevel(self.root);ui=Suite(root,self.db,False);i=next(i for i,m in enumerate(MODULES) if m[1]=='Reporting');ui.tree.selection_set('m'+str(i));ui.refresh();w=ui.open_selected();self.assertIsInstance(w.winfo_children()[0],ReportWorkspace);self.assertEqual(w.winfo_children()[0].origin.get(),'declared-real');self.assertIs(ui.open_tool('report'),w)
