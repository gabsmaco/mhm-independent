import unittest, tkinter as tk, tempfile, shutil
from tkinter import ttk
from unittest.mock import patch
from pathlib import Path
from capture_bundle import capture
import app

class GuiBundleCancel(unittest.TestCase):
    def check_cancel(self, confirm, answers, expected_calls):
        try: root=tk.Tk()
        except tk.TclError: self.skipTest('Display indisponível')
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); src=p/'src'; src.mkdir(); z=p/'capture.zip'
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
            with patch.object(app.Path,'home',return_value=p), patch.object(app.tk,'Tk',return_value=root), patch.object(root,'mainloop',side_effect=loop), patch.object(app.filedialog,'askopenfilename',return_value=str(z)), patch.object(app.messagebox,'askyesno',return_value=confirm), patch.object(app.simpledialog,'askstring',side_effect=answers) as dialog, patch.object(app.messagebox,'showinfo') as info, patch.object(app.messagebox,'showerror') as error, patch.object(app,'import_waveform') as ingest:
                app.main()
                ingest.assert_not_called(); info.assert_not_called(); error.assert_not_called()
                self.assertEqual(dialog.call_count,expected_calls)
            self.assertFalse((p/'mhm.sqlite').exists())
    def test_cancel_confirmation(self): self.check_cancel(False,[],0)
    def test_cancel_first_metadata(self): self.check_cancel(True,[None],1)
    def test_cancel_last_metadata(self): self.check_cancel(True,['Motor','H','1024','mm/s',None],5)
