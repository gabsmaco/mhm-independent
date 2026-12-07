import unittest, tkinter as tk
from tkinter import ttk
from unittest.mock import patch
import app
class GuiSmoke(unittest.TestCase):
    def test_launch_and_cancel_bundle(self):
        try: root=tk.Tk()
        except tk.TclError: self.skipTest('Display indisponível')
        def walk(w):
            for c in w.winfo_children():
                yield c
                yield from walk(c)
        def loop():
            root.update_idletasks()
            button=next(w for w in walk(root) if isinstance(w,ttk.Button) and w.cget('text')=='Receber pacote ZIP')
            button.invoke()
        try:
            with patch.object(app.tk,'Tk',return_value=root),patch.object(root,'mainloop',side_effect=loop),patch.object(app.filedialog,'askopenfilename',return_value='') as dialog:
                app.main(); dialog.assert_called_once()
        finally: root.destroy()
