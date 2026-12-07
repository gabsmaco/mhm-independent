from contextlib import closing
import unittest, tkinter as tk, tempfile, sqlite3, shutil
from tkinter import ttk
from unittest.mock import patch
from pathlib import Path
from capture_bundle import capture
import app

class GuiBundleE2E(unittest.TestCase):
    def test_waveform_to_panel(self):
        try: root=tk.Tk()
        except tk.TclError: self.skipTest('Display indisponível')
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
                root.update_idletasks()
                button('Receber pacote ZIP').invoke()
                tree=next(w for w in walk(root) if isinstance(w,ttk.Treeview))
                tree.selection_set(tree.get_children()[0])
                button('Importar CSV selecionado').invoke()
                button('Abrir painel').invoke()
            with patch.object(app.Path,'home',return_value=p), patch.object(app.tk,'Tk',return_value=root), patch.object(root,'mainloop',side_effect=loop), patch.object(app.filedialog,'askopenfilename',return_value=str(z)), patch.object(app.messagebox,'askyesno',return_value=True), patch.object(app.simpledialog,'askstring',side_effect=['DEMO','H','1024','mm/s','2026-11-26T12:00:00Z']), patch.object(app.messagebox,'showinfo') as info, patch.object(app.messagebox,'showerror') as error, patch.object(app,'tempfile') as temp, patch.object(app.webbrowser,'open') as browser:
                temp.mkdtemp.return_value=str(p)
                app.main()
                error.assert_not_called(); info.assert_called_once(); browser.assert_called_once_with((p/'painel.html').as_uri())
            self.assertIn('DEMO / H',(p/'painel.html').read_text())
            with closing(sqlite3.connect(db)) as c, c:
                self.assertEqual(c.execute('select source_name,synthetic from import_audit').fetchone(),('exports/signal.csv',1))
