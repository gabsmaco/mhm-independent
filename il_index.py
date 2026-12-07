"""Local, offline IL index; accepts ZIP of textual IL, never loads DLLs."""
import argparse
from contextlib import closing
import re
import sqlite3
import zipfile
from pathlib import Path

CLASS = re.compile(r'^\.class (.+)$')
METHOD = re.compile(r'^  \.method (.+?) // token (0x[0-9a-fA-F]+) RVA (0x[0-9a-fA-F]+)')
INSTR = re.compile(r'^    IL_([0-9a-fA-F]+): (\S+)(?: (.*?))?(?: // (0x[0-9a-fA-F]+))?$')

def build(source, target):
    target = Path(target)
    if target.exists():
        raise FileExistsError(str(target))
    try:
        with closing(sqlite3.connect(str(target))) as db, db, zipfile.ZipFile(source) as z:
            db.executescript('''CREATE TABLE assembly(id INTEGER PRIMARY KEY,name TEXT UNIQUE);
            CREATE TABLE class(id INTEGER PRIMARY KEY,assembly INTEGER,name TEXT);
            CREATE TABLE method(id INTEGER PRIMARY KEY,class INTEGER,name TEXT,token TEXT,rva TEXT);
            CREATE TABLE instruction(method INTEGER,offset INTEGER,opcode TEXT,operand TEXT,token TEXT);''')
            for name in sorted(z.namelist()):
                if not name.endswith('/code.il.txt'): continue
                aid = db.execute('INSERT INTO assembly(name) VALUES(?)',(name.rsplit('/',1)[0],)).lastrowid
                cid = mid = None
                pending = []
                with z.open(name) as stream:
                    for raw in stream:
                        line = raw.decode('utf-8').rstrip('\r\n')
                        c = CLASS.match(line)
                        m = METHOD.match(line)
                        i = INSTR.match(line)
                        if c:
                            cid = db.execute('INSERT INTO class(assembly,name) VALUES(?,?)',(aid,c[1])).lastrowid
                            mid = None
                        elif m and cid is not None:
                            mid = db.execute('INSERT INTO method(class,name,token,rva) VALUES(?,?,?,?)',(cid,*m.groups())).lastrowid
                        elif i and mid is not None:
                            pending.append((mid,int(i[1],16),i[2],i[3],i[4]))
                            if len(pending)>=10000:
                                db.executemany('INSERT INTO instruction VALUES(?,?,?,?,?)',pending); pending.clear()
                db.executemany('INSERT INTO instruction VALUES(?,?,?,?,?)',pending)
            db.executescript('CREATE INDEX method_name ON method(name); CREATE INDEX class_name ON class(name); CREATE INDEX instr_method ON instruction(method); CREATE INDEX method_class ON method(class);')
            return {t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('assembly','class','method','instruction')}
    except Exception:
        if target.exists(): target.unlink()
        raise

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('source'); p.add_argument('target'); a=p.parse_args(); print(build(a.source,a.target))
