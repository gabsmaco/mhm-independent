import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from diagnostics import VERSION

class AcceptanceTests(unittest.TestCase):
    def test_cli_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'relatório teste.json'
            cmd = [sys.executable, str(Path(__file__).with_name('app.py')), '--self-test', str(output)]
            self.assertEqual(subprocess.run(cmd, timeout=30).returncode, 0)
            original = output.read_bytes()
            report = json.loads(original)
            self.assertEqual(report['version'], VERSION)
            self.assertEqual(report['status'], 'ok')
            self.assertTrue(report['benchmark']['synthetic'])
            self.assertEqual(subprocess.run(cmd, timeout=30).returncode, 1)
            self.assertEqual(output.read_bytes(), original)
    def test_invalid_arguments(self):
        self.assertEqual(subprocess.run([sys.executable, str(Path(__file__).with_name('app.py')), '--invalid'], timeout=30).returncode, 2)
