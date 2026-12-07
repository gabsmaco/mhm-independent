from contextlib import closing
import unittest, tkinter as tk, tempfile, shutil, sqlite3
from tkinter import ttk
from unittest.mock import patch
from pathlib import Path
from capture_bundle import capture
import app

class GuiBundleErrors(unittest.TestCase):
    def test_invalid_rate_then_retry(self):
        try: root=tk.Tk()
        except tk.TclError: self.skipTest('Display indisponivel')
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); src=p/'src'; src.mkdir(); db=p/'mhm.sqlite'; z=p/'capture.zip'
            shutil.copy(Path(__file__).with_name('amostra_sintetica.csv'),src/'signal.csv')
            capture(src,dict(origin='synthetic',device_model='demo',software_version='demo',export_operation='demo'),z)
            def walk(w):
                for c in w.winfo_children():
                    yield c
                    yield from walk(c)
            def button(label):
                return next(w for w in walk(root) if isinstance(w,ttk.Button) and w.cget('text')==label)
            def loop():
                root.update_idletasks(); button('Receber pacote ZIP').invoke()
                tree=next(w for w in walk(root) if isinstance(w,ttk.Treeview))
                tree.selection_set(tree.get_children()[0]); b=button('Importar CSV selecionado')
                b.invoke(); self.assertFalse(db.exists()); error.assert_called_once(); info.assert_not_called()
                b.invoke(); info.assert_called_once(); error.assert_called_once()
            args=['Motor','H','0','mm/s','2026-11-26T12:00:00Z','Motor','H','1024','mm/s','2026-11-26T12:00:00Z']
            with patch.object(app.Path,'home',return_value=p), patch.object(app.tk,'Tk',return_value=root), patch.object(root,'mainloop',side_effect=loop), patch.object(app.filedialog,'askopenfilename',return_value=str(z)), patch.object(app.messagebox,'askyesno',return_value=True), patch.object(app.simpledialog,'askstring',side_effect=args), patch.object(app.messagebox,'showinfo') as info, patch.object(app.messagebox,'showerror') as error:
                app.main()
            with closing(sqlite3.connect(db)) as c, c:
                self.assertEqual(c.execute('select count(*) from import_audit').fetchone()[0],1)
