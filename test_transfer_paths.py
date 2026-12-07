import unittest, tempfile, zipfile
import unittest.mock
from pathlib import Path
from transfer_paths import validate_paths
from capture_bundle import capture
from receive_bundle import verify

class PortableTransferTests(unittest.TestCase):
    def test_invalid_paths(self):
        for names in [['exports/A.csv','exports/a.csv'], ['exports/CON.txt'], ['exports/a.'], ['exports/a '], ['exports/a:b'], ['exports/a','exports/A/b'], ['exports/é','exports/e\u0301']]:
            with self.subTest(names=names), self.assertRaises(ValueError): validate_paths(names)
    def test_valid(self):
        validate_paths(['exports/Medições/rota 1.csv','exports/rota 2.csv'])
    def test_capture_rejects_before_creation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); src=root/'src'; src.mkdir(); (src/'normal.txt').write_text('synthetic'); out=root/'out.zip'
            with unittest.mock.patch('capture_bundle.validate_paths',side_effect=ValueError('synthetic failure')), self.assertRaises(ValueError): capture(src,dict(origin='synthetic',device_model='demo',software_version='demo',export_operation='demo'),out)
            self.assertFalse(out.exists())
    def test_receive_rejects_collision(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'out.zip'
            with zipfile.ZipFile(out,'w') as z:
                z.writestr('manifest.json','{}'); z.writestr('exports/A','x'); z.writestr('exports/a','y')
            with self.assertRaisesRegex(ValueError,'Colisão'): verify(out)
