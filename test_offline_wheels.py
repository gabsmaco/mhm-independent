import tempfile
import unittest
from pathlib import Path
from offline_wheels import prepare, validate

class OfflineWheels(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.wheel = self.root / 'numpy-1.26.4-demo.whl'
        self.wheel.write_bytes(b'synthetic, not a real wheel')

    def test_roundtrip(self):
        prepare(self.root)
        self.assertEqual(validate(self.root), 1)

    def test_tampering(self):
        prepare(self.root)
        self.wheel.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            validate(self.root)

    def test_extra_file(self):
        prepare(self.root)
        (self.root / 'unexpected.exe').touch()
        with self.assertRaises(ValueError):
            validate(self.root)

    def test_missing_numpy(self):
        self.wheel.unlink()
        (self.root / 'other.whl').touch()
        with self.assertRaises(ValueError):
            prepare(self.root)
