import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from acceptance import write_gui_report

class GuiAcceptance(unittest.TestCase):
    def test_failure_no_report(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'report.json'
            def fail(): raise RuntimeError('simulated')
            with self.assertRaises(RuntimeError): write_gui_report(p, fail)
            self.assertFalse(p.exists())
    def test_real_window(self):
        if sys.platform != 'win32' and not os.environ.get('DISPLAY'): self.skipTest('no display')
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'aceite gráfico.json'
            cmd = [sys.executable, str(Path(__file__).with_name('app.py')), '--gui-test', str(p)]
            self.assertEqual(subprocess.run(cmd, timeout=30).returncode, 0)
            original = p.read_bytes()
            self.assertEqual(json.loads(original)['check'], 'gui_mapped')
            self.assertEqual(subprocess.run(cmd, timeout=30).returncode, 1)
            self.assertEqual(p.read_bytes(), original)
