"""Opt-in, non-destructive migration of waveform databases to schema revision 1."""
import argparse
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from backup import snapshot


def migrate(source, destination):
    destination = Path(destination).absolute()
    if destination.exists():
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(prefix='.mhm-migrate-', dir=destination.parent) as folder:
        staged = Path(folder) / 'staged.sqlite'
        snapshot(source, staged, purpose='staging')
        with closing(sqlite3.connect(staged)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            version = conn.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0, 1):
                raise ValueError('Versao de esquema desconhecida')
            columns = {r[1] for r in conn.execute('PRAGMA table_info(measurements)')}
            if not {'id','asset','point','timestamp','fs','unit','synthetic','sha256','waveform','metrics'} <= columns:
                raise ValueError('Esquema de medicoes incompativel')
            conn.execute('CREATE INDEX IF NOT EXISTS mhm_measurements_history_v1 ON measurements(asset, point, timestamp)')
            conn.execute('PRAGMA user_version=1')
            if conn.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                raise ValueError('Banco inconsistente')
            if conn.execute('PRAGMA foreign_key_check').fetchone() is not None:
                raise ValueError('Referencias inconsistentes')
        os.link(staged, destination)
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source'); parser.add_argument('destination')
    args = parser.parse_args()
    print(migrate(args.source, args.destination))
