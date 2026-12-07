import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from diagnostics import VERSION

ROOT=Path(__file__).resolve().parent
class CentralRelease(unittest.TestCase):
    def test_gui_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'aceite gráfico.json'
            cmd=[sys.executable,str(ROOT/'suite.py'),'--gui-test',str(p)]
            self.assertEqual(subprocess.run(cmd,timeout=40).returncode,0)
            before=p.read_bytes()
            self.assertEqual(json.loads(before)['version'],VERSION)
            self.assertEqual(json.loads(before)['check'],'gui_mapped')
            self.assertEqual(subprocess.run(cmd,timeout=40).returncode,1)
            self.assertEqual(p.read_bytes(),before)
    def test_core_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'core.json'
            cmd=[sys.executable,str(ROOT/'suite.py'),'--self-test',str(p)]
            self.assertEqual(subprocess.run(cmd,timeout=40).returncode,0)
            before=p.read_bytes()
            self.assertEqual(json.loads(before)['benchmark']['records'],3)
            self.assertEqual(subprocess.run(cmd,timeout=40).returncode,1)
            self.assertEqual(p.read_bytes(),before)
    def test_build_separate(self):
        s=(ROOT/'preparar_central_portatil_windows.cmd').read_text()
        for token in ('--onedir','--name MHM_Central suite.py','release_manifest.py verify','release_acceptance.py','--self-test','--gui-test','if exist "dist\\MHM_Central"'):
            self.assertIn(token,s)
        self.assertIn('--name MHM_Independente app.py',(ROOT/'preparar_instalador_windows.cmd').read_text())
