"""Sondas reproduziveis da auditoria inicial de 07/12/2026 (Claude).
Somente dados sinteticos, banco temporario; nao altera o repositorio.
Uso: python auditoria/sondas_20261207.py [N_dashboard]   (requer numpy; dashboard usa a pasta raiz)
"""
import sys, os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.argv=[sys.argv[0], ROOT] + (sys.argv[1:] or ["400"])

# ---- Sondas de banco, tempo e migracao (achados P1-1, P1-2, P1-3, P2-1, P2-2, P2-3)
import os, sqlite3, tempfile, json
sys.path.insert(0, ROOT); _cwd=os.getcwd(); os.chdir(tempfile.mkdtemp())
import numpy as np
from mhm import ingest, analyze
from scalar_history import ingest_scalars
from migration import migrate
from scalar_migration import migrate_scalars
from backup import snapshot
from history import history
open('w.csv','w').write('value\n'+'\n'.join(str(np.sin(i/3)) for i in range(64)))
open('s.csv','w').write('asset,point,timestamp,unit,metric,value,synthetic\nA,P,2026-01-01T00:00:00Z,mm/s,rms,1.2,true\n')
# P-A: same instant, different offset => duplicated measurement
i1=ingest('db.sqlite','w.csv','A','P',100,'mm/s','2026-01-01T12:00:00-03:00',True)[0]
i2=ingest('db.sqlite','w.csv','A','P',100,'mm/s','2026-01-01T15:00:00+00:00',True)[0]
i3=ingest('db.sqlite','w.csv','A','P',100,'mm/s','2026-01-01T15:00:00Z',True)[0]
print('PA same instant ids:',i1,i2,i3, 'rows:',len(history('db.sqlite',synthetic=True)))
# P-B: mixed DB migrations
ingest_scalars('db.sqlite','s.csv')
try: migrate_scalars('db.sqlite','m_s.sqlite'); print('PB scalar migrate OK')
except Exception as e: print('PB scalar migrate on mixed DB ->',type(e).__name__,e)
migrate('db.sqlite','m_w.sqlite')
c=sqlite3.connect('m_w.sqlite'); print('PB after waveform migration user_version=',c.execute('PRAGMA user_version').fetchone(), 'scalar index exists?', bool(c.execute("select 1 from sqlite_master where name='mhm_scalar_history_v1'").fetchone())); c.close()
# P-C: scalar-only DB backup via default snapshot (as app.py does)
ingest_scalars('only_s.sqlite','s.csv')
try: snapshot('only_s.sqlite','bk.sqlite'); print('PC scalar-only backup OK')
except Exception as e: print('PC scalar-only backup ->',type(e).__name__,e)
# P-D: foreign keys in import connection
c=sqlite3.connect('db.sqlite'); print('PD foreign_keys default:',c.execute('PRAGMA foreign_keys').fetchone()[0])
c.execute('PRAGMA foreign_keys=OFF'); c.execute("INSERT INTO import_audit(measurement_id,source_name,sha256,byte_count,synthetic) VALUES(9999,'x','y',1,1)"); c.commit()
print('PD orphan audit row accepted (FK not enforced)'); c.close()
# P-E: timestamp not validated for future/absurd, legacy w/o tz
try: ingest('db.sqlite','w.csv','A','P',100,'mm/s','9999-12-31T23:59:59+14:00',True); print('PE far-future timestamp accepted')
except Exception as e: print('PE',e)
# P-F: huge fs / tiny n -> dominant ok? fs=1e308
try: print('PF', analyze(np.sin(np.arange(8)),1e308)[0]['resolution_hz'])
except Exception as e: print('PF',type(e).__name__,e)
# P-G: whitespace-only asset vs asset with spaces creates separate series
ingest('db.sqlite','w.csv','A ','P',100,'mm/s','2026-02-01T00:00:00Z',True)
print('PG assets:', sorted({r['asset'] for r in history('db.sqlite',synthetic=True)}))

# ---- Sondas numericas (achado P1-4)
import math
from spectrum_lab import spectrum
from spectral_metrics_lab import window_metrics, band_rms
from mhm import analyze
fs=1024.; n=1024; t=np.arange(n)/fs
for f0,label in [(50.,'on-bin'),(50.5,'half-bin')]:
    x=2.0*np.sin(2*np.pi*f0*t)+0.3
    for k in ['rectangular','hann','hamming','flattop']:
        f,a,p=spectrum(x,fs,k); print(f'{label:8} {k:11} peak={a.max():.4f} @ {f[a.argmax()]:.2f}Hz  band_rms(all)={band_rms(p,fs,n,0,fs/2):.4f} (true AC rms {2/math.sqrt(2):.4f})')
m,_,_=analyze(2*np.sin(2*np.pi*50*t)+0.3,fs); print('analyze',{k:round(v,4) for k,v in m.items()})
for k in ['rectangular','hann','hamming','flattop']: print(k, {a:round(b,4) for a,b in window_metrics(n,fs,k).items()})

# ---- Escala do painel HTML (achado P2-7)
import time
os.chdir(tempfile.mkdtemp())
import numpy as np
from mhm import ingest
from history import history
from dashboard import render
rng=np.random.default_rng(1)
N=int(sys.argv[2]); t0=time.time()
for i in range(N):
    open('w.csv','w').write('value\n'+'\n'.join(f'{v:.6f}' for v in rng.normal(size=2048)))
    ingest('db.sqlite','w.csv',f'A{i%10}',f'P{i%4}',2048,'mm/s',f'2026-01-01T00:{i//60%60:02d}:{i%60:02d}Z',True)
ti=time.time()-t0
t0=time.time(); h=history('db.sqlite',synthetic=True); th=time.time()-t0
t0=time.time(); html=render('db.sqlite'); td=time.time()-t0
c=sqlite3.connect('db.sqlite'); print(c.execute("EXPLAIN QUERY PLAN SELECT id FROM measurements WHERE synthetic=1 AND asset='A1'").fetchall())
print(f'N={N} ingest {ti/N*1000:.1f} ms/each; history {th*1000:.0f} ms; dashboard {td:.1f} s, {len(html)/1e6:.1f} MB; db {os.path.getsize("db.sqlite")/1e6:.1f} MB')
