"""P2-6: the domain/persistence core must import and work with Tkinter absent (headless CI, servers)."""
import subprocess, sys, textwrap, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BLOCK = "import sys\nfor m in ('tkinter','tkinter.ttk','tkinter.filedialog','tkinter.messagebox','tkinter.simpledialog'): sys.modules[m]=None\n"
CORE = ['mhm','history','scalar_history','scalar_audit','audit','backup','migration','scalar_migration','migration_v2','batch_import','routes','route_store',
        'route_review','technical_report','dashboard','diagnostics','bundle_import','calibration','demo_data','alert_log','spectrum_lab','unit_conversion_lab','safe_read','app_core','webui.api','webui.server']

def run(code):
    return subprocess.run([sys.executable, '-c', BLOCK + textwrap.dedent(code)], capture_output=True, text=True, cwd=ROOT, timeout=120)

class Headless(unittest.TestCase):
    def test_core_modules_import_without_tk(self):
        for mod in CORE:
            with self.subTest(mod):
                r = run(f'import {mod}'); self.assertEqual(r.returncode, 0, r.stderr[-400:])

    def test_core_workflow_runs_without_tk(self):
        r = run('''
            import tempfile, pathlib
            from app_core import import_measurement, export_panel, export_audit
            d = pathlib.Path(tempfile.mkdtemp()); w = d/'w.csv'; w.write_text('value\\n0\\n1\\n0\\n-1\\n'); db = d/'x.sqlite'
            import_measurement(db, w, 'A', 'H', '4', 'mm/s', '2026-11-25T12:00:00-03:00', True)
            export_panel(db, d/'p.html', True); print(export_audit(db, d/'a.json'))
        ''')
        self.assertEqual(r.returncode, 0, r.stderr[-400:]); self.assertIn("'ok': 1", r.stdout)

    def test_app_still_reexports_the_same_functions(self):
        try: import app
        except ImportError: self.skipTest('Tkinter indisponivel: a GUI nao pode ser importada neste ambiente')
        import app_core
        for n in ('import_measurement', 'export_panel', 'import_batch', 'export_audit', 'export_route_review', 'save_review_result', 'review_rows'):
            self.assertIs(getattr(app, n), getattr(app_core, n), n)

if __name__ == '__main__': unittest.main()
