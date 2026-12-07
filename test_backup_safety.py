import sqlite3, tempfile, unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from backup import snapshot

class BackupSafety(unittest.TestCase):
    def test_publish_failure_preserves_source_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src=root/'source.db'; dst=root/'dest.db'
            with closing(sqlite3.connect(src)) as c, c:
                c.execute('CREATE TABLE measurements(x)'); c.execute('INSERT INTO measurements VALUES(42)')
            original=src.read_bytes()
            with patch('backup.os.link',side_effect=OSError('simulated publication failure')):
                with self.assertRaises(OSError): snapshot(src,dst)
            self.assertEqual(src.read_bytes(),original)
            self.assertFalse(dst.exists()); self.assertFalse(list(root.glob('.mhm-backup-*')))
            snapshot(src,dst)
            with closing(sqlite3.connect(dst)) as c:
                self.assertEqual(c.execute('SELECT x FROM measurements').fetchone(),(42,))
