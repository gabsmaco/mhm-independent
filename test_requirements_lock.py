"""P2-5: one pinned, hash-locked NumPy for every installer path."""
import re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
read = lambda n: (ROOT / n).read_text(encoding='utf-8')

def pins(text):
    return re.findall(r'^\s*([A-Za-z0-9_.-]+)==([0-9][^\s\;]*)', text, re.M)

class Lock(unittest.TestCase):
    def test_lock_pins_numpy_with_valid_sha256_hashes(self):
        t = read('requirements-lock.txt'); self.assertEqual([n for n, _ in pins(t)], ['numpy'])
        hashes = re.findall(r'--hash=sha256:([0-9a-f]+)', t); self.assertGreaterEqual(len(hashes), 3)
        self.assertTrue(all(len(h) == 64 for h in hashes)); self.assertEqual(len(hashes), len(set(hashes)))

    def test_all_requirement_files_agree_on_the_version(self):
        v = {name: dict(pins(read(name))).get('numpy') for name in ('requirements.txt', 'requirements-offline.txt', 'requirements-lock.txt')}
        self.assertEqual(len(set(v.values())), 1, v); self.assertIsNotNone(v['requirements.txt'])

    def test_online_installer_uses_the_lock_with_hash_checking(self):
        c = read('instalar_windows.cmd'); self.assertIn('--require-hashes', c); self.assertIn('requirements-lock.txt', c)
        self.assertNotRegex(c, r'-r requirements\.txt')

    def test_lock_lists_the_wheels_of_the_supported_targets(self):
        t = read('requirements-lock.txt'); self.assertIn('cp312', t); self.assertIn('win_amd64', t)   # Windows 10/11 x64, Python 3.12

if __name__ == '__main__': unittest.main()
