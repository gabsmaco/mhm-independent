"""Consistent SQLite snapshots, without overwriting existing files."""
import argparse, os, sqlite3, tempfile
from pathlib import Path
from contextlib import closing

# Tables created by MHM itself. A database must hold at least one of them, so
# arbitrary SQLite files are still refused while scalar-only databases work.
MHM_TABLES = ("measurements", "scalar_history", "neutral_routes")

def snapshot(source, destination, *, required_table=None):
    """required_table: None = any MHM table; str or iterable = at least one of those."""
    accepted = MHM_TABLES if required_table is None else ((required_table,) if isinstance(required_table, str) else tuple(required_table))
    if not accepted: raise ValueError('required_table vazio')
    source=Path(source).resolve(); destination=Path(destination).resolve()
    if not source.is_file(): raise FileNotFoundError(source)
    if destination.exists(): raise FileExistsError(destination)
    fd,tmp=tempfile.mkstemp(prefix='.mhm-backup-',dir=destination.parent); os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise ValueError('Backup inconsistente')
            marks=','.join('?'*len(accepted))
            if not dst.execute(f"SELECT 1 FROM sqlite_master WHERE type='table' AND name IN ({marks})", accepted).fetchone(): raise ValueError('Banco sem tabela requerida')
        # Connections must close before publishing, particularly on Windows.
        os.link(tmp,destination) # atomic no-overwrite publication; requires hard-link support
    finally:
        os.unlink(tmp)
    return destination

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('destination'); a=p.parse_args(); print(snapshot(a.source,a.destination))
