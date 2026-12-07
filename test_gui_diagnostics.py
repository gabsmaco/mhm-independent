import json, tempfile, tkinter as tk, unittest, zipfile
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch
import app

class GuiDiagnostics(unittest.TestCase):
    def test_cancel_success_and_existing_destination(self):
        try: root=tk.Tk()
        except tk.TclError: self.skipTest('Display indisponivel')
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); out=p/'report.zip'; db=p/'mhm.sqlite'
            def walk(w):
                for c in w.winfo_children():
                    yield c
                    yield from walk(c)
            def loop():
                root.update_idletasks()
                b=next(w for w in walk(root) if isinstance(w,ttk.Button) and w.cget('text')=='Exportar diagnóstico')
                b.invoke(); self.assertFalse(out.exists()); confirm.assert_not_called()
                b.invoke(); self.assertFalse(out.exists())
                b.invoke(); self.assertTrue(out.exists()); self.assertFalse(db.exists())
                original=out.read_bytes()
                with zipfile.ZipFile(out) as z:
                    self.assertEqual(json.loads(z.read('diagnostico.json'))['database']['status'],'unavailable')
                b.invoke(); error.assert_called_once(); self.assertEqual(out.read_bytes(),original)
            with patch.object(app.Path,'home',return_value=p), patch.object(app.tk,'Tk',return_value=root), patch.object(root,'mainloop',side_effect=loop), patch.object(app.filedialog,'asksaveasfilename',side_effect=['',str(out),str(out),str(out)]), patch.object(app.messagebox,'askyesno',side_effect=[False,True,True]) as confirm, patch.object(app.messagebox,'showerror') as error:
                app.main()
