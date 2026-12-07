import json, tempfile, unittest
from pathlib import Path
import demo_natal

class DemoNatal(unittest.TestCase):
    def test_full_flow_is_synthetic_complete_and_states_csi_status(self):
        with tempfile.TemporaryDirectory() as d:
            lines = []; r = demo_natal.run(Path(d) / 'saida', days=6, samples=256, out=lines.append)
            self.assertTrue(r['synthetic']); self.assertEqual(r['measurements'], 36)
            for f in ('demo.sqlite', 'backup.sqlite', 'restaurado.sqlite', 'relatorio.html', 'relatorio.json', 'painel.html', 'roteiro.json'): self.assertIn(f, r['files'])
            self.assertEqual(len([l for l in lines if l.startswith('[ok]')]), 7); self.assertIn('SEM integracao', lines[-1])
            self.assertTrue(json.loads((Path(d) / 'saida' / 'roteiro.json').read_text())['synthetic'])

    def test_refuses_a_non_empty_folder_and_leaves_it_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'x.txt').write_text('keep')
            with self.assertRaises(FileExistsError): demo_natal.run(d, out=lambda s: None)
            self.assertEqual([p.name for p in Path(d).iterdir()], ['x.txt'])
