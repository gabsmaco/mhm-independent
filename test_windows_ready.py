import tempfile, unittest
from pathlib import Path
from mhm import ingest
from dashboard import render
from audit import verify
from backup import snapshot

class WindowsReady(unittest.TestCase):
    def test_full_flow_unicode_spaces(self):
        with tempfile.TemporaryDirectory(prefix='MHM teste ç ') as folder:
            root=Path(folder); db=root/'medições.sqlite'; src=root/'onda.csv'
            src.write_text('value\n0\n1\n0\n-1\n',encoding='utf-8')
            ingest(db,src,'Motor','H',4,'mm/s','2026-11-26T00:00:00-03:00',True)
            self.assertIn('Motor',render(db,True))
            self.assertEqual(verify(db)[0]['status'],'ok')
            copy=snapshot(db,root/'cópia.sqlite')
            self.assertEqual(verify(copy),verify(db))
            db.rename(root/'renomeado.sqlite')
    def test_launch_files(self):
        root=Path(__file__).parent
        self.assertIn('app.py',(root/'iniciar_windows.cmd').read_text())
        self.assertIn('unittest discover',(root/'instalar_windows.cmd').read_text())
