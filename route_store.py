"""Persist neutral route snapshots, independently of measurement records."""
import sqlite3, json
from contextlib import closing
from pathlib import Path
from routes import load_route


def import_route(db, source, name):
    name = name.strip()
    if not name:
        raise ValueError('Informe o nome da rota')
    route = load_route(source)
    payload = json.dumps(route, ensure_ascii=False, allow_nan=False)
    with closing(sqlite3.connect(db)) as c, c:
        c.execute('CREATE TABLE IF NOT EXISTS neutral_routes (id INTEGER PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT NOT NULL, payload TEXT NOT NULL, UNIQUE(name,sha256))')
        c.execute('INSERT OR IGNORE INTO neutral_routes(name,sha256,payload) VALUES(?,?,?)', (name,route['source_sha256'],payload))
        return c.execute('SELECT id FROM neutral_routes WHERE name=? AND sha256=?',(name,route['source_sha256'])).fetchone()[0]


def list_routes(db):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='neutral_routes'").fetchone():
            return []
        return [dict(id=i,name=n,route=json.loads(p)) for i,n,p in c.execute('SELECT id,name,payload FROM neutral_routes ORDER BY id')]


def export_saved(db, route_id, output):
    row = next((r for r in list_routes(db) if r['id']==route_id),None)
    if row is None:
        raise ValueError('Rota inexistente')
    with open(output,'x',encoding='utf-8') as f:
        json.dump(row['route'],f,ensure_ascii=False,indent=2,allow_nan=False)
