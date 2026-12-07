"""Consistent SQLite snapshots, without overwriting existing files."""
import argparse, os, sqlite3, tempfile
from pathlib import Path
from contextlib import closing

def snapshot(source, destination, *, required_table="measurements"):
    source=Path(source).resolve(); destination=Path(destination).resolve()
    if not source.is_file(): raise FileNotFoundError(source)
    if destination.exists(): raise FileExistsError(destination)
    fd,tmp=tempfile.mkstemp(prefix='.mhm-backup-',dir=destination.parent); os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise ValueError('Backup inconsistente')
            if not dst.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (required_table,)).fetchone(): raise ValueError('Banco sem tabela requerida')
        # Connections must close before publishing, particularly on Windows.
        os.link(tmp,destination) # atomic no-overwrite publication; requires hard-link support
    finally:
        os.unlink(tmp)
    return destination

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('destination'); a=p.parse_args(); print(snapshot(a.source,a.destination))
