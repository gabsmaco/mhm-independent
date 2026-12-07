"""ALERT.LOG: operational alert log of the product (not the transactional audit trail).

One JSON object per line, UTC, stable event codes, sanitised text. Written only AFTER a real outcome is known.
Design rules (see docs/ALERT_LOG_RUNBOOK.md):
  * never raises and never blocks the caller for long: any failure falls back to a rate-limited stderr line;
  * no recursion (a log call made while logging is dropped);
  * safe for several processes (advisory lock around write + rotation), size rotation with bounded retention;
  * private files (0600 / 0700 on POSIX); default location is OUTSIDE the repository;
  * no credentials, raw waveforms, personal paths or customer values: text and fields are sanitised at the door;
  * repeated events are aggregated per (code, component); CRITICAL is never suppressed.
Standard library only; headless (no Tk, no NumPy).
"""
import argparse, atexit, contextlib, contextvars, errno, json, numbers, os, platform, re, shutil, sqlite3, sys, threading, time, traceback, uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

LEVELS = {'INFO': 20, 'WARNING': 30, 'ERROR': 40, 'CRITICAL': 50}

# Stable event codes: (default level, event name). Never renumber; only add.
CODES = {
    'MHM-1001': ('INFO', 'APP_START'), 'MHM-1002': ('INFO', 'APP_END'), 'MHM-1003': ('INFO', 'LOG_SUPPRESSED'),
    'MHM-1004': ('WARNING', 'PREVIOUS_SESSION_ABNORMAL_END'), 'MHM-1005': ('WARNING', 'ALERT_LOG_EVENTS_LOST'),
    'MHM-2001': ('INFO', 'IMPORT_OK'), 'MHM-2002': ('WARNING', 'INPUT_REJECTED'), 'MHM-2003': ('INFO', 'BATCH_IMPORT_DONE'), 'MHM-2004': ('ERROR', 'WEB_REQUEST_FAILED'),
    'MHM-3001': ('CRITICAL', 'DB_INTEGRITY_FAILED'), 'MHM-3002': ('ERROR', 'AUDIT_MISMATCH'), 'MHM-3003': ('INFO', 'AUDIT_OK'),
    'MHM-4001': ('INFO', 'BACKUP_OK'), 'MHM-4002': ('ERROR', 'BACKUP_FAILED'), 'MHM-4003': ('WARNING', 'BACKUP_REJECTED'),
    'MHM-4004': ('INFO', 'RESTORE_OK'), 'MHM-4005': ('ERROR', 'RESTORE_FAILED'),
    'MHM-5001': ('INFO', 'MIGRATION_OK'), 'MHM-5002': ('WARNING', 'MIGRATION_BLOCKED'), 'MHM-5003': ('ERROR', 'MIGRATION_FAILED'),
    'MHM-5004': ('WARNING', 'MIGRATION_REJECTED'),
    'MHM-6001': ('WARNING', 'CALC_REJECTED'),
    'MHM-7001': ('ERROR', 'CSI_FAILURE'),            # reserved: there is no CSI execution path yet, nothing emits it
    'MHM-8001': ('INFO', 'RESOURCE_SNAPSHOT'), 'MHM-8002': ('WARNING', 'LOW_DISK_SPACE'), 'MHM-8003': ('WARNING', 'LOW_MEMORY'),
    'MHM-9001': ('CRITICAL', 'UNHANDLED_EXCEPTION'), 'MHM-9999': ('ERROR', 'UNKNOWN_EVENT_CODE'),
}

_cid = contextvars.ContextVar('mhm_alert_cid', default=None)
_busy = threading.local()

# ---------------------------------------------------------------- sanitising
_CTRL = re.compile(r'[\x00-\x1f\x7f-\x9f]+')
_WINPATH = re.compile(r'(?<![\w])[A-Za-z]:[\\/](?:[^\s\\/\'"]+[\\/])*([^\s\\/\'"]+)')
_POSIXPATH = re.compile(r'(?<![\w.~])/(?:[^\s/\'"]+/)+([^\s/\'"]+)')
_BEARER = re.compile(r'(?i)\bbearer\s+\S+')
_SECRET = re.compile(r'(?i)\b(password|passwd|pwd|secret|token|api[_-]?key|apikey|authorization|credential|senha)\b(\s*[=:]\s*)("[^"]*"|\'[^\']*\'|\S+)')
_EMAIL = re.compile(r'\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b')
_HEX = re.compile(r'\b[A-Fa-f0-9]{40,}\b')
_QUOTED = re.compile(r'\'[^\']*\'|"[^"]*"')
_KEY = re.compile(r'^[a-z][a-z0-9_]{0,39}$')
_BLOCKED = {'password', 'passwd', 'secret', 'token', 'key', 'auth', 'authorization', 'credential', 'credentials', 'waveform', 'raw', 'values',
            'blob', 'data', 'payload', 'content', 'path', 'email', 'user', 'username', 'senha'}
MAX_TEXT = 300
MAX_FIELD_TEXT = 120

def sanitize_text(value, limit=MAX_TEXT):
    s = _CTRL.sub(' ', str(value))
    s = _WINPATH.sub(r'…/\1', s); s = _POSIXPATH.sub(r'…/\1', s)
    home = os.path.expanduser('~')
    if len(home) > 1: s = s.replace(home, '~')
    s = _BEARER.sub('Bearer [REDACTED]', s); s = _SECRET.sub(r'\1\2[REDACTED]', s)
    s = _EMAIL.sub('[EMAIL]', s); s = _HEX.sub('[HEX]', s)
    s = re.sub(r'\s{2,}', ' ', s).strip()
    return s if len(s) <= limit else s[:limit - 1] + '…'

def sanitize_exception(exc, limit=160):
    """Exception text without quoted values: messages such as float('x') errors would otherwise echo input data."""
    return sanitize_text(_QUOTED.sub("'…'", str(exc)), limit)

def sanitize_fields(fields):
    out = {}
    for k, v in fields.items():
        if not isinstance(k, str) or not _KEY.match(k): continue
        if _BLOCKED & set(k.split('_')): out[k] = '[REDACTED]'; continue
        if v is None or isinstance(v, (bool, int)): out[k] = v
        elif isinstance(v, numbers.Integral): out[k] = int(v)
        elif isinstance(v, numbers.Real): out[k] = float(v) if -1e300 < float(v) < 1e300 else None
        elif isinstance(v, str):
            out[k] = re.sub(r'[^0-9a-f]', '', v.lower())[:12] if k == 'sha256' or k.endswith('_sha256') else sanitize_text(v, MAX_FIELD_TEXT)
        elif isinstance(v, (bytes, bytearray, memoryview)): out[k] = f'[bytes n={len(v)}]'
        elif isinstance(v, (list, tuple, set, frozenset, dict)): out[k] = f'[{type(v).__name__} n={len(v)}]'
        else: out[k] = f'[{type(v).__name__}]'
    return out

# ---------------------------------------------------------------- configuration
def log_dir():
    d = os.environ.get('MHM_LOG_DIR')
    if d: return Path(d)
    if os.name == 'nt': return Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local') / 'MHM-Independent' / 'logs'
    return Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state') / 'mhm-independent' / 'logs'

def _env_int(name, default, lo, hi):
    try: return min(hi, max(lo, int(os.environ[name])))
    except (KeyError, ValueError): return default

def _version():
    try:
        from diagnostics import VERSION
        return str(VERSION)
    except Exception:
        return 'unknown'

def _pid_alive(pid):
    try:
        if os.name == 'nt':                                   # best effort; untested on Windows
            import ctypes
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
            if not h: return False
            ctypes.windll.kernel32.CloseHandle(h); return True
        os.kill(int(pid), 0); return True
    except ProcessLookupError: return False
    except Exception: return True                              # unknown -> do not claim an abnormal end

def _now_iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.') + f'{int(t * 1000) % 1000:03d}Z'

# ---------------------------------------------------------------- the log
class AlertLog:
    def __init__(self, path, *, codes=None, component='app', max_bytes=5 * 1024 * 1024, backups=5, min_level='INFO', rate_burst=5, rate_window=60.0,
                 error_burst=20, clock=time.time, stderr=None, lock_timeout=2.0, fsync_level='WARNING', version=None, run_id=None):
        self.path = Path(path); self.codes = dict(CODES if codes is None else codes); self.component = component
        self.max_bytes = max(200, int(max_bytes)); self.backups = max(1, int(backups)); self.min_level = min_level if min_level in LEVELS else 'INFO'
        self.rate_burst = max(1, int(rate_burst)); self.error_burst = max(1, int(error_burst)); self.rate_window = float(rate_window)
        self.clock = clock; self._stderr = stderr; self.lock_timeout = float(lock_timeout); self.fsync_level = fsync_level
        self.version = version or _version(); self.run_id = run_id or uuid.uuid4().hex[:12]
        self._rate = {}; self._lost = 0; self._last_note = -1e18; self._tlock = threading.Lock()
        self._started = None; self._marker = None; self._atexit = False

    # ---- public
    def log(self, code, message='', *, level=None, component=None, cid=None, **fields):
        """Returns True if the event reached the file. Never raises."""
        if getattr(_busy, 'on', False): return False          # no recursion
        _busy.on = True
        try: return self._log(code, message, level, component, cid, fields)
        except Exception as exc:                                # the log must never break the caller
            self._note(f'erro interno do log ({type(exc).__name__})', code); return False
        finally: _busy.on = False

    def flush_suppressed(self):
        for (code, comp), st in list(self._rate.items()):
            if st['suppressed'] > 0:
                n, st['suppressed'] = st['suppressed'], 0
                self._log('MHM-1003', 'eventos repetidos suprimidos', None, comp, None, {'of': code, 'suppressed': n}, bypass=True)

    # ---- internals
    def _log(self, code, message, level, component, cid, fields, bypass=False):
        extra = ''
        if code not in self.codes: message, code, extra = f'codigo desconhecido {sanitize_text(code, 40)}: {message}', 'MHM-9999', ''
        default, event = self.codes[code]
        level = level if level in LEVELS else default
        if LEVELS[level] < LEVELS[self.min_level]: return False
        comp = sanitize_text(component or self.component, 40); frames = fields.pop('_frames', None)
        suppressed = 0
        if not bypass and level != 'CRITICAL':
            ok, suppressed = self._admit(level, (code, comp), self.clock())
            if not ok: return False
        rec = {'ts': _now_iso(self.clock()), 'level': level, 'code': code, 'event': event, 'component': comp, 'msg': sanitize_text(message),
               'run': self.run_id, 'cid': cid or _cid.get() or uuid.uuid4().hex[:12], 'ver': self.version, 'pid': os.getpid()}
        f = sanitize_fields(fields)
        if frames: f['frames'] = frames
        rec['f'] = f
        if suppressed: rec['suppressed'] = suppressed
        data = (json.dumps(rec, ensure_ascii=True, separators=(',', ':'), allow_nan=False) + '\n').encode('ascii')
        if self._lost:
            lost = {'ts': rec['ts'], 'level': 'WARNING', 'code': 'MHM-1005', 'event': 'ALERT_LOG_EVENTS_LOST', 'component': 'alert_log', 'msg': 'eventos nao gravados enquanto o log estava indisponivel',
                    'run': self.run_id, 'cid': rec['cid'], 'ver': self.version, 'pid': rec['pid'], 'f': {'lost': self._lost}}
            data = (json.dumps(lost, ensure_ascii=True, separators=(',', ':')) + '\n').encode('ascii') + data
        try: self._append(data, level)
        except Exception as exc:
            self._lost += 1; self._note(f'{type(exc).__name__}', f'{code} {rec["msg"]}'); return False
        self._lost = 0
        return True

    def _admit(self, level, key, now):
        with self._tlock:
            st = self._rate.get(key)
            if st is None or now - st['start'] >= self.rate_window:
                carried = st['suppressed'] if st else 0
                if len(self._rate) > 1000: self._rate.clear()
                self._rate[key] = {'start': now, 'count': 1, 'suppressed': 0}; return True, carried
            if st['count'] < (self.error_burst if level == 'ERROR' else self.rate_burst): st['count'] += 1; return True, 0
            st['suppressed'] += 1; return False, 0

    def _note(self, why, what):
        now = self.clock()
        if now - self._last_note < 60: return
        self._last_note = now
        try:
            err = self._stderr or sys.stderr; err.write(f'ALERT.LOG INDISPONIVEL ({sanitize_text(why, 60)}): {sanitize_text(what, 160)}\n'); err.flush()
        except Exception: pass

    def _try_lock(self, fd):
        try:
            if os.name == 'nt':
                import msvcrt; msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl; fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError: return False

    def _unlock(self, fd):
        try:
            if os.name == 'nt':
                import msvcrt; os.lseek(fd, 0, 0); msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl; fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError: pass

    def _ensure_dir(self, d):
        if d.is_dir(): return
        d.mkdir(parents=True, exist_ok=True)
        if os.name == 'posix':
            with contextlib.suppress(OSError): os.chmod(d, 0o700)

    def _append(self, data, level):
        self._ensure_dir(self.path.parent)
        lockfd = os.open(str(self.path) + '.lock', os.O_RDWR | os.O_CREAT, 0o600)
        try:
            deadline = time.monotonic() + self.lock_timeout
            while not self._try_lock(lockfd):
                if time.monotonic() >= deadline: raise OSError(errno.ETIMEDOUT, 'lock do ALERT.LOG ocupado')
                time.sleep(0.002)
            try:
                fd = os.open(str(self.path), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                try:
                    if os.name == 'posix' and os.fstat(fd).st_mode & 0o077: os.fchmod(fd, 0o600)
                    size = os.fstat(fd).st_size
                    if size > 0 and size + len(data) > self.max_bytes:
                        os.close(fd); fd = None; self._rotate()
                        fd = os.open(str(self.path), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                    if os.write(fd, data) != len(data): raise OSError(errno.EIO, 'escrita parcial')
                    if LEVELS[level] >= LEVELS[self.fsync_level]: os.fsync(fd)
                finally:
                    if fd is not None: os.close(fd)
            finally: self._unlock(lockfd)
        finally: os.close(lockfd)

    def _rotate(self):
        for i in range(self.backups - 1, 0, -1):
            src = Path(f'{self.path}.{i}')
            if src.exists(): os.replace(src, f'{self.path}.{i + 1}')
        os.replace(self.path, f'{self.path}.1')

    # ---- sessions
    def start_session(self, component=None):
        if self._started is not None: return self.run_id
        self._started = self.clock(); comp = component or self.component
        sdir = self.path.parent / 'sessions'
        try:
            self._ensure_dir(sdir)
            for m in sdir.glob('*.json'):
                try: old = json.loads(m.read_text(encoding='utf-8'))
                except (OSError, ValueError): continue
                if old.get('run') == self.run_id or _pid_alive(old.get('pid', 0)): continue
                self.log('MHM-1004', 'sessao anterior terminou sem registro de encerramento (processo nao existe mais); causa nao determinada por este log', component='alert_log',
                         previous_run=old.get('run'), previous_started=old.get('started'), previous_component=old.get('component'))
                with contextlib.suppress(OSError): m.unlink()
            self._marker = sdir / f'{self.run_id}.json'
            tmp = self._marker.with_suffix('.tmp'); fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as fh: json.dump({'run': self.run_id, 'pid': os.getpid(), 'started': _now_iso(self._started), 'component': comp}, fh)
            os.replace(tmp, self._marker)
        except Exception as exc: self._note(type(exc).__name__, 'marcador de sessao')
        info = {'python': platform.python_version(), 'sqlite': sqlite3.sqlite_version, 'os': f'{platform.system()} {platform.release()}'}
        if 'numpy' in sys.modules: info['numpy'] = getattr(sys.modules['numpy'], '__version__', '?')
        self.log('MHM-1001', 'inicio de sessao', component=comp, **info)
        if not self._atexit: atexit.register(self.end_session); self._atexit = True
        return self.run_id

    def end_session(self):
        if self._started is None: return
        started, self._started = self._started, None
        self.flush_suppressed(); self.log('MHM-1002', 'fim normal de sessao', duration_s=round(self.clock() - started, 3))
        if self._marker is not None:
            with contextlib.suppress(OSError): self._marker.unlink()

# ---------------------------------------------------------------- module-level default instance
_instance = None
_ilock = threading.Lock()

def configure(path=None, **kw):
    global _instance
    with _ilock: _instance = AlertLog(path or log_dir() / 'alert.log', **kw)
    return _instance

def open_log(filename='alert.log', **kw):
    """A log file in the log directory, with size/retention/level taken from MHM_LOG_* (used for alert.log and vm-alert.log)."""
    lvl = os.environ.get('MHM_LOG_LEVEL', 'INFO').upper()
    kw.setdefault('max_bytes', _env_int('MHM_LOG_MAX_BYTES', 5 * 1024 * 1024, 200, 1 << 32)); kw.setdefault('backups', _env_int('MHM_LOG_BACKUPS', 5, 1, 1000))
    kw.setdefault('min_level', lvl if lvl in LEVELS else 'INFO')
    return AlertLog(log_dir() / filename, **kw)

def get():
    global _instance
    with _ilock:
        if _instance is None: _instance = open_log('alert.log')
        return _instance

def reset():
    global _instance
    with _ilock: _instance = None

def event(code, message='', **kw): return get().log(code, message, **kw)
def start_session(component='app'): return get().start_session(component)
def end_session(): return get().end_session()

@contextlib.contextmanager
def correlation(cid=None):
    token = _cid.set(cid or uuid.uuid4().hex[:12])
    try: yield _cid.get()
    finally: _cid.reset(token)

def unhandled(exc_type, exc, tb, component='app'):
    frames = [{'f': f'{Path(fr.filename).name}:{fr.lineno}', 'fn': sanitize_text(fr.name, 60)} for fr in traceback.extract_tb(tb)[-8:]]
    return get().log('MHM-9001', f'excecao nao tratada: {sanitize_exception(exc)}', component=component, exc=getattr(exc_type, '__name__', 'Exception'), _frames=frames)

def hook_tk_callbacks(widget, component='app'):
    """Record exceptions raised inside Tk callbacks. `widget` may be a Toplevel: the hook lives on the Tk root, once."""
    try:
        base = widget.nametowidget('.')
        if getattr(base, '_mhm_alert_hooked', False): return False
        original = base.report_callback_exception
        def report(exc, val, tb):
            unhandled(exc, val, tb, component); original(exc, val, tb)
        base.report_callback_exception = report; base._mhm_alert_hooked = True
        return True
    except Exception: return False                              # logging must never stop the GUI from opening

_hooks_installed = False
def install_excepthooks(component='app'):
    global _hooks_installed
    if _hooks_installed: return
    _hooks_installed = True; prev = sys.excepthook; prev_thread = threading.excepthook
    def hook(t, e, tb):
        if not issubclass(t, KeyboardInterrupt): unhandled(t, e, tb, component)
        prev(t, e, tb)
    def thook(args):
        if args.exc_type is not SystemExit: unhandled(args.exc_type, args.exc_value, args.exc_traceback, component)
        prev_thread(args)
    sys.excepthook = hook; threading.excepthook = thook

# ---------------------------------------------------------------- resources
def resource_snapshot(paths=()):
    r = {}
    try:
        info = {}
        with open('/proc/meminfo', encoding='ascii') as fh:
            for line in fh:
                k, _, v = line.partition(':')
                if k in ('MemTotal', 'MemAvailable'): info[k] = int(v.split()[0])
        if info.get('MemTotal'):
            r['mem_total_mb'] = info['MemTotal'] // 1024; r['mem_avail_pct'] = round(100 * info.get('MemAvailable', 0) / info['MemTotal'], 1)
    except (OSError, ValueError): pass
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        r['rss_peak_mb'] = round(peak / (1024 * 1024 if sys.platform == 'darwin' else 1024), 1)
    except (ImportError, OSError, ValueError): pass
    for i, p in enumerate(paths):
        try:
            u = shutil.disk_usage(p); key = 'disk' if i == 0 else f'disk{i}'
            r[f'{key}_free_gb'] = round(u.free / 2 ** 30, 2); r[f'{key}_free_pct'] = round(100 * u.free / u.total, 1)
        except OSError: pass
    return r

def resource_state(snap, min_free_pct=10.0, min_free_gb=1.0):
    """('low_disk' | 'low_memory' | 'ok') for a resource_snapshot() result."""
    if any(k.endswith('_free_pct') and v < min_free_pct or k.endswith('_free_gb') and v < min_free_gb for k, v in snap.items()): return 'low_disk'
    return 'low_memory' if snap.get('mem_avail_pct', 100) < min_free_pct else 'ok'

def record_resources(paths=(), component='resources', min_free_pct=10.0, min_free_gb=1.0, only_alerts=False):
    snap = resource_snapshot(paths); state = resource_state(snap, min_free_pct, min_free_gb)
    if state == 'low_disk': return event('MHM-8002', 'pouco espaco livre em disco', component=component, **snap)
    if state == 'low_memory': return event('MHM-8003', 'pouca memoria disponivel', component=component, **snap)
    if only_alerts: return False                            # routine snapshots are noise; only report a problem
    return event('MHM-8001', 'uso de recursos', component=component, **snap)

# ---------------------------------------------------------------- CLI
def _files(directory):
    base = Path(directory) / 'alert.log'
    rot = sorted((p for p in base.parent.glob('alert.log.*') if p.suffix[1:].isdigit()), key=lambda p: -int(p.suffix[1:]))
    return [p for p in rot + [base] if p.is_file()]

def _records(directory):
    for p in _files(directory):
        for n, line in enumerate(p.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            if not line.strip(): continue
            try: yield p, n, json.loads(line), None
            except ValueError: yield p, n, None, line

def main(argv=None):
    ap = argparse.ArgumentParser(description='Leitura do ALERT.LOG (somente leitura)'); ap.add_argument('--dir', default=None, help='pasta dos logs (padrao: MHM_LOG_DIR ou pasta de estado do usuario)')
    sub = ap.add_subparsers(dest='cmd', required=True); sub.add_parser('where'); sub.add_parser('summary'); sub.add_parser('check')
    t = sub.add_parser('tail'); t.add_argument('-n', type=int, default=20); t.add_argument('--level', choices=list(LEVELS)); t.add_argument('--code')
    a = ap.parse_args(argv); d = Path(a.dir) if a.dir else log_dir()
    if a.cmd == 'where': print(d); return 0
    if a.cmd == 'check':
        bad = total = 0
        for _, _, rec, raw in _records(d): total += 1; bad += rec is None
        print(f'linhas={total} malformadas={bad}'); return 1 if bad else 0
    recs = [r for _, _, r, _ in _records(d) if r]
    if a.cmd == 'summary':
        print(f'eventos={len(recs)}'); print('por nivel:', dict(Counter(r.get('level') for r in recs)))
        for (code, ev), n in sorted(Counter((r.get('code'), r.get('event')) for r in recs).items()): print(f'  {code} {ev}: {n}')
        if recs: print('periodo:', recs[0].get('ts'), '->', recs[-1].get('ts'))
        return 0
    sel = [r for r in recs if (not a.level or LEVELS.get(r.get('level'), 0) >= LEVELS[a.level]) and (not a.code or r.get('code') == a.code)]
    for r in sel[-max(1, a.n):]:
        extra = ' '.join(f'{k}={v}' for k, v in (r.get('f') or {}).items() if k != 'frames')
        print(f"{r.get('ts')} {r.get('level'):8s} {r.get('code')} {r.get('component')}: {r.get('msg')} {extra}".rstrip())
    return 0

if __name__ == '__main__': sys.exit(main())
