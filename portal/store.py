"""Local support portal storage prototype. No HTTP exposure."""
import hashlib, secrets, sqlite3
from contextlib import closing
from pathlib import Path


def digest(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def create(db, name, version, category, description, priority='normal'):
    protocol = secrets.token_hex(12)
    token = secrets.token_urlsafe(32)
    with closing(sqlite3.connect(db)) as c, c:
        c.executescript(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8'))
        c.execute('INSERT INTO tickets(protocol,token_hash,name,version,category,description,priority) VALUES(?,?,?,?,?,?,?)',
                  (protocol,digest(token),name.strip(),version.strip(),category,description.strip(),priority))
    return protocol, token


def lookup(db, protocol, token):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        c.row_factory=sqlite3.Row
        row=c.execute('SELECT protocol,version,category,priority,status,created_at FROM tickets WHERE protocol=? AND token_hash=?',(protocol,digest(token))).fetchone()
        if row is None:
            return None
        result = dict(row)
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ticket_replies'").fetchone():
            result['respostas'] = [dict(r) for r in c.execute('SELECT status,message,created_at FROM ticket_replies WHERE protocol=? ORDER BY id', (protocol,))]
        return result
