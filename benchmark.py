"""Synthetic, local benchmark; not a Windows minimum requirement measurement."""
import argparse, csv, json, platform, sqlite3, tempfile, time
from pathlib import Path
import numpy as np
from mhm import ingest
from audit import verify
from backup import snapshot

def run(samples=4096, records=20):
    if not 4 <= samples <= 65536 or not 1 <= records <= 100: raise ValueError('benchmark limits')
    with tempfile.TemporaryDirectory(prefix='mhm-benchmark-') as folder:
        root=Path(folder); src=root/'wave.csv'; db=root/'data.sqlite'
        with src.open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f); w.writerow(['value']); w.writerows((float(x),) for x in np.sin(2*np.pi*32*np.arange(samples)/samples))
        start=time.perf_counter()
        for i in range(records):
            ingest(db,src,'Synthetic',str(i),float(samples),'mm/s','2026-01-01T00:00:00Z',True)
        elapsed=time.perf_counter()-start
        start=time.perf_counter(); audit=verify(db); audit_time=time.perf_counter()-start
        if len(audit)!=records or any(r['status']!='ok' for r in audit): raise RuntimeError('audit failed')
        start=time.perf_counter(); copy=snapshot(db,root/'backup.sqlite'); backup_time=time.perf_counter()-start
        if verify(copy)!=audit: raise RuntimeError('backup mismatch')
        return {'synthetic':True,'system':platform.system(),'python':platform.python_version(),'numpy':np.__version__,'sqlite':sqlite3.sqlite_version,'samples_per_record':samples,'records':records,'database_bytes':db.stat().st_size,'backup_bytes':copy.stat().st_size,'import_seconds':elapsed,'audit_seconds':audit_time,'backup_seconds':backup_time}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--samples',type=int,default=4096); p.add_argument('--records',type=int,default=20); a=p.parse_args(); print(json.dumps(run(a.samples,a.records),indent=2))
