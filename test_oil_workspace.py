import tempfile, tkinter as tk, unittest
from pathlib import Path
from oil_workspace import OilWorkspace
from oil_trend import FIELDS
from suite import Suite,MODULES

class OilWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=tk.Tk();self.addCleanup(self.root.destroy)
        self.ui=OilWorkspace(self.root);self.root.update()
        self.path=Path(self.tmp.name)/'oil.csv'
        self.path.write_text(','.join(FIELDS)+'\nA,P,2026-11-01T00:00:00Z,Fe,ppm,10,true\nA,P,2026-11-21T00:00:00Z,Fe,ppm,35,true\nA,P,2026-11-01T00:00:00Z,Fe,mg/L,2,true\nA,P,2026-11-01T00:00:00Z,Fe,ppm,99,false\n')
    def load(self):
        self.assertTrue(self.ui.load(self.path));self.root.update()
        self.ui.series.current(1);self.ui.show_series()
    def test_load_readonly(self):
        before=self.path.read_bytes();self.load();self.assertEqual(self.path.read_bytes(),before);self.assertIn('35 ppm',self.ui.summary.cget('text'));self.assertEqual(len(self.ui.table.get_children()),2)
    def test_origin_separated(self):
        self.load();self.ui.origin.set(False);self.ui.refresh();self.assertEqual(len(self.ui.keys),1);self.assertIn('99 ppm',self.ui.summary.cget('text'))
    def test_unit_separated(self):
        self.load();self.assertEqual(len(self.ui.keys),2);self.ui.series.current(0);self.ui.show_series();self.assertIn('2 mg/L',self.ui.summary.cget('text'))
    def test_limits(self):
        self.load();self.ui.low.set('0');self.ui.high.set('30');self.assertTrue(self.ui.apply_limits());self.assertIn('Fora do limite',self.ui.summary.cget('text'));self.assertEqual(len(self.ui.canvas.find_withtag('limit')),2)
    def test_limit_does_not_leak(self):
        self.load();self.ui.low.set('0');self.ui.high.set('30');self.ui.apply_limits();self.ui.series.current(0);self.ui.show_series();self.assertIn('Sem limite',self.ui.summary.cget('text'))
    def test_invalid_limits_preserve(self):
        self.load();self.ui.low.set('0');self.ui.high.set('30');self.ui.apply_limits();self.ui.high.set('nan');self.assertFalse(self.ui.apply_limits());self.assertEqual(self.ui.limits[self.ui.selected()],(0,30))
    def test_remove_limits(self):
        self.load();self.ui.low.set('0');self.ui.high.set('30');self.ui.apply_limits();self.ui.clear_limits();self.assertFalse(self.ui.limits);self.assertIn('Sem limite',self.ui.summary.cget('text'))
    def test_failed_load_clears(self):
        self.load();self.path.write_text('invalid');self.assertFalse(self.ui.load(self.path));self.assertFalse(self.ui.groups);self.assertFalse(self.ui.table.get_children());self.assertFalse(self.ui.canvas.find_withtag('trend'))
    def test_graph(self):
        self.load();self.assertTrue(self.ui.canvas.find_withtag('trend'))
    def test_central(self):
        db=Path(self.tmp.name)/'unused.sqlite';root=tk.Toplevel(self.root);ui=Suite(root,db,False);i=next(i for i,m in enumerate(MODULES) if m[1]=='OilView');ui.tree.selection_set('m'+str(i));ui.refresh();w=ui.open_selected();self.assertIsNotNone(w);self.assertFalse(db.exists());self.assertFalse(w.winfo_children()[0].origin.get());self.assertIs(ui.open_tool('oil'),w)
