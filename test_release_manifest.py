import tempfile
import unittest
from pathlib import Path
from release_manifest import create, verify

class ReleaseManifestTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.file = self.root / 'MHM teste.exe'
        self.file.write_bytes(b'synthetic executable placeholder')
        create(self.root)

    def test_roundtrip(self):
        self.assertEqual(verify(self.root), 1)
        with self.assertRaises(FileExistsError):
            create(self.root)

    def test_modified(self):
        self.file.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            verify(self.root)

    def test_missing(self):
        (self.root / 'other').write_bytes(b'x')
        self.file.unlink()
        with self.assertRaises(ValueError):
            verify(self.root)

    def test_extra(self):
        (self.root / 'extra').write_bytes(b'x')
        with self.assertRaises(ValueError):
            verify(self.root)
