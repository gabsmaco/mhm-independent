"""Read-only verification of stored waveform bytes against import records."""
from contextlib import closing
import argparse, hashlib, json, sqlite3
from pathlib import Path

def verify(db):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'measurements' not in tables: raise ValueError('Banco sem medições')
        events={}
        if 'import_audit' in tables:
            for i,h,n,s in c.execute('SELECT measurement_id,sha256,byte_count,synthetic FROM import_audit'):
                events.setdefault(i,[]).append((h,n,s))
        result=[]
        for i,h,raw,s in c.execute('SELECT id,sha256,waveform,synthetic FROM measurements ORDER BY id'):
            actual=hashlib.sha256(raw).hexdigest()
            ev=events.pop(i,[])
            status='mismatch' if actual!=h or any(e!=(actual,len(raw),s) for e in ev) else ('ok' if ev else 'legacy_untracked')
            result.append(dict(id=i,status=status,events=len(ev)))
        result.extend(dict(id=i,status='orphan',events=len(ev)) for i,ev in events.items())
        return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('db');a=p.parse_args();r=verify(a.db);print(json.dumps(r,indent=2));raise SystemExit(int(any(x['status']!='ok' for x in r)))
