"""Independent scalar row fingerprints; not signatures or proof of origin."""
import hashlib, json, sqlite3
from contextlib import closing
from pathlib import Path

COLUMNS='asset,point,timestamp,unit,metric,value,synthetic,sha256,source_line,source_name'

def fingerprint(row):
    return hashlib.sha256(json.dumps(list(row),ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()

def verify_scalars(db):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        c.execute('BEGIN')
        tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        events=dict(((h,n),f) for h,n,f in c.execute('SELECT sha256,source_line,fingerprint FROM scalar_audit')) if 'scalar_audit' in tables else {}
        result=[]
        if 'scalar_history' in tables:
            for row in c.execute('SELECT '+COLUMNS+' FROM scalar_history ORDER BY sha256,source_line'):
                key=row[7:9]; expected=events.pop(key,None)
                try: status='legacy_untracked' if expected is None else ('ok' if fingerprint(row)==expected else 'mismatch')
                except (ValueError,TypeError): status='mismatch'
                result.append(dict(kind='scalar',sha256=key[0],source_line=key[1],status=status))
        result.extend(dict(kind='scalar',sha256=h,source_line=n,status='orphan') for h,n in events)
        return result
