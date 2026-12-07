"""Local operator CLI. Access controlled by OS permissions on the database.
Never expose this interface over HTTP. No tokens are displayed.
"""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path


def connect(db):
    c = sqlite3.connect(Path(db).resolve().as_uri() + '?mode=rw', uri=True)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c


def list_tickets(db):
    with closing(connect(db)) as c:
        return [dict(r) for r in c.execute('SELECT protocol,version,category,priority,status,created_at FROM tickets ORDER BY created_at DESC,protocol')]


def respond(db, protocol, status, message):
    message = message.strip()
    if status not in ('aberto', 'atendimento', 'resolvido') or not 1 <= len(message) <= 4000:
        raise ValueError('Status ou resposta inválidos')
    with closing(connect(db)) as c, c:
        c.execute('BEGIN IMMEDIATE')
        row = c.execute('SELECT status FROM tickets WHERE protocol=?', (protocol,)).fetchone()
        if row is None:
            raise ValueError('Chamado inexistente')
        c.execute('''CREATE TABLE IF NOT EXISTS ticket_replies (
            id INTEGER PRIMARY KEY, protocol TEXT NOT NULL REFERENCES tickets(protocol),
            previous_status TEXT NOT NULL, status TEXT NOT NULL, message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
        c.execute('INSERT INTO ticket_replies(protocol,previous_status,status,message) VALUES(?,?,?,?)', (protocol,row['status'],status,message))
        c.execute('UPDATE tickets SET status=? WHERE protocol=?', (status,protocol))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',default='tickets.sqlite')
    sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('list')
    r=sub.add_parser('respond'); r.add_argument('protocol'); r.add_argument('status'); r.add_argument('message')
    a=p.parse_args()
    if a.action=='list': print(json.dumps(list_tickets(a.db),ensure_ascii=True,indent=2))
    else: respond(a.db,a.protocol,a.status,a.message)

if __name__=='__main__': main()
