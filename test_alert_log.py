"""ALERT.LOG core: structured JSON lines, redaction, rotation, permissions, concurrency, failure isolation, rate limiting, sessions."""
import errno, io, json, os, re, signal, subprocess, sys, tempfile, textwrap, unittest
from pathlib import Path
from unittest.mock import patch
import alert_log
from alert_log import AlertLog, sanitize_text, sanitize_fields

ROOT = Path(__file__).resolve().parent
POSIX = os.name == 'posix'

def lines(path): return [json.loads(l) for l in Path(path).read_text(encoding='utf-8').splitlines() if l.strip()]

class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.dir = Path(t.name) / 'logs'; self.path = self.dir / 'alert.log'
        self.err = io.StringIO()
        self.clock = [1_800_000_000.0]
    def mk(self, **kw):
        kw.setdefault('stderr', self.err); kw.setdefault('clock', lambda: self.clock[0]); return AlertLog(self.path, **kw)

class Format(Base):
    def test_line_is_one_json_object_with_required_fields(self):
        a = self.mk(); self.assertTrue(a.log('MHM-4001', 'backup concluido', component='backup', size_bytes=123))
        (r,) = lines(self.path)
        self.assertRegex(r['ts'], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$')
        self.assertEqual((r['level'], r['code'], r['event'], r['component']), ('INFO', 'MHM-4001', 'BACKUP_OK', 'backup'))
        for k in ('run', 'cid', 'ver', 'pid', 'msg', 'f'): self.assertIn(k, r)
        self.assertEqual(r['f'], {'size_bytes': 123}); self.assertEqual(r['pid'], os.getpid())

    def test_level_can_be_overridden_and_unknown_inputs_never_raise(self):
        a = self.mk(); a.log('MHM-4001', 'x', level='ERROR'); a.log('NAO-EXISTE', 'x'); a.log('MHM-4001', 'x', level='BANANA')
        rs = lines(self.path); self.assertEqual(rs[0]['level'], 'ERROR')
        self.assertEqual(rs[1]['code'], 'MHM-9999'); self.assertEqual(rs[2]['level'], 'INFO')   # bad level -> code default

    def test_min_level_filters_below_threshold(self):
        a = self.mk(min_level='WARNING'); self.assertFalse(a.log('MHM-4001', 'info')); self.assertTrue(a.log('MHM-4002', 'err'))
        self.assertEqual(len(lines(self.path)), 1)

    def test_each_run_has_its_own_id_and_cid_is_propagated(self):
        a, b = self.mk(), self.mk(); self.assertNotEqual(a.run_id, b.run_id)
        with alert_log.correlation('abc123'): a.log('MHM-4001', 'x')
        a.log('MHM-4001', 'y'); rs = lines(self.path); self.assertEqual(rs[0]['cid'], 'abc123'); self.assertNotEqual(rs[1]['cid'], 'abc123')

class Redaction(unittest.TestCase):
    def test_secrets_are_masked(self):
        for raw in ('password=hunter2', 'token: abc123XYZ', 'api_key="k-9999"', 'Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig', 'senha=minhasenha', 'secret = s3cr3t'):
            with self.subTest(raw):
                out = sanitize_text('falha ' + raw + ' fim'); self.assertIn('[REDACTED]', out)
                for leak in ('hunter2', 'abc123XYZ', 'k-9999', 'eyJhbGci', 'minhasenha', 's3cr3t'): self.assertNotIn(leak, out)

    def test_personal_and_absolute_paths_are_reduced(self):
        home = os.path.expanduser('~')
        for raw in (f'erro em {home}/projetos/cliente/banco.sqlite', r'erro C:\Users\maria\Documents\cliente\onda.csv', "No such file: '/var/tmp/cliente-x/onda.csv'"):
            with self.subTest(raw):
                out = sanitize_text(raw); self.assertNotIn(home, out); self.assertNotIn('maria', out); self.assertNotIn('cliente', out.replace('cliente-x', '')) if 'maria' in raw else None
                self.assertNotRegex(out, r'(/[^/\s]+){3,}')
        self.assertIn('banco.sqlite', sanitize_text(f'erro em {home}/p/c/banco.sqlite'))          # basename kept: useful, not personal

    def test_ordinary_units_and_dates_survive(self):
        s = 'limite 10 mm/s em 25/12/2026 e 3 km/h'; self.assertEqual(sanitize_text(s), s)

    def test_emails_and_long_hex_masked(self):
        out = sanitize_text('contato joao.silva@empresa.com chave ' + 'ab' * 32); self.assertNotIn('joao', out); self.assertNotIn('abab', out)

    def test_control_characters_cannot_forge_log_lines(self):
        out = sanitize_text('ok\n{"level":"CRITICAL","code":"MHM-9001"}\r\x1b[31m'); self.assertNotIn('\n', out); self.assertNotIn('\r', out); self.assertNotIn('\x1b', out)

    def test_message_is_truncated(self): self.assertLessEqual(len(sanitize_text('x' * 5000)), 400)

    def test_fields_drop_raw_data_and_secrets(self):
        f = sanitize_fields({'n': 3, 'ok': True, 'ratio': 0.5, 'nan': float('nan'), 'waveform': [1, 2, 3], 'values': [1.0] * 10, 'password': 'x', 'token': 't', 'blob': b'\x00\x01',
                             'unit': 'mm/s', 'sha256': 'a' * 64, 'path': '/home/u/x.csv', 'Bad Key!': 1, 'lista': [1, 2, 3], 'big': 'z' * 900, 'obj': object()})
        self.assertEqual((f['n'], f['ok'], f['ratio'], f['unit']), (3, True, 0.5, 'mm/s')); self.assertIsNone(f['nan'])
        for k in ('waveform', 'values', 'password', 'token', 'blob', 'path'): self.assertEqual(f[k], '[REDACTED]', k)
        self.assertEqual(f['sha256'], 'a' * 12); self.assertNotIn('Bad Key!', f); self.assertEqual(f['lista'], '[list n=3]'); self.assertLessEqual(len(f['big']), 140); self.assertEqual(f['obj'], '[object]')
        json.dumps(f, allow_nan=False)

    def test_secret_in_message_never_reaches_disk(self):
        with tempfile.TemporaryDirectory() as d:
            a = AlertLog(Path(d) / 'a.log', stderr=io.StringIO()); a.log('MHM-2002', 'rejeitado password=hunter2 /home/maria/x/y/z.csv', password='hunter2', waveform=[0.123456, 0.654321])
            raw = (Path(d) / 'a.log').read_text(); self.assertNotIn('hunter2', raw); self.assertNotIn('maria', raw); self.assertNotIn('0.123456', raw)

class Rotation(Base):
    def test_rotates_by_size_and_keeps_limited_history(self):
        a = self.mk(max_bytes=600, backups=3, rate_burst=10**9)
        for i in range(60): a.log('MHM-4001', f'evento numero {i:03d}', n=i)
        files = sorted(p.name for p in self.dir.glob('alert.log*') if not p.name.endswith('.lock'))
        self.assertEqual(files, ['alert.log', 'alert.log.1', 'alert.log.2', 'alert.log.3'])             # never more than backups + 1
        for p in self.dir.glob('alert.log*'):
            if not p.name.endswith('.lock'): self.assertLessEqual(p.stat().st_size, 600 + 400)
        newest = lines(self.path)[-1]; self.assertEqual(newest['f']['n'], 59)                          # most recent event is in the live file
        allnums = [r['f']['n'] for n in ('alert.log.3', 'alert.log.2', 'alert.log.1', 'alert.log') for r in lines(self.dir / n)]
        self.assertEqual(allnums, sorted(allnums)); self.assertEqual(allnums[-1], 59)                  # chronological, nothing duplicated
        self.assertEqual(len(allnums), len(set(allnums)))

    def test_no_rotation_below_limit(self):
        a = self.mk(max_bytes=10_000_000, backups=3, rate_burst=10**9)
        for i in range(50): a.log('MHM-4001', 'x')
        self.assertEqual([p.name for p in self.dir.glob('alert.log*') if not p.name.endswith('.lock')], ['alert.log'])

    def test_env_configuration(self):
        with patch.dict(os.environ, {'MHM_LOG_MAX_BYTES': '700', 'MHM_LOG_BACKUPS': '2', 'MHM_LOG_DIR': str(self.dir)}):
            alert_log.reset(); a = alert_log.get()
            for i in range(40): a.log('MHM-4001', f'evento {i}', component=f'c{i}')      # distinct components: no rate-limit bucket sharing
            self.assertEqual(a.path, self.dir / 'alert.log'); self.assertEqual(a.backups, 2); self.assertEqual(a.max_bytes, 700)
            files = [p for p in self.dir.glob('alert.log*') if not p.name.endswith('.lock')]
            self.assertEqual(len(files), 3)                                             # live + 2 backups, because rotation did happen
        alert_log.reset()

@unittest.skipUnless(POSIX, 'permission bits are POSIX-only')
class Permissions(Base):
    def test_files_and_directory_are_private(self):
        a = self.mk(max_bytes=400, backups=2, rate_burst=10**9)
        for i in range(20): a.log('MHM-4001', f'evento {i}')
        self.assertGreaterEqual(len([p for p in self.dir.glob('alert.log.*') if not p.name.endswith('.lock')]), 2)   # rotated files exist and are checked below
        self.assertEqual(self.dir.stat().st_mode & 0o777, 0o700)
        for p in self.dir.iterdir(): self.assertEqual(p.stat().st_mode & 0o077, 0, p.name)

    def test_loose_existing_file_is_tightened(self):
        self.dir.mkdir(parents=True); self.path.write_text(''); os.chmod(self.path, 0o666); self.mk().log('MHM-4001', 'x'); self.assertEqual(self.path.stat().st_mode & 0o077, 0)

    def test_unwritable_directory_falls_back_to_stderr_without_raising(self):
        self.dir.mkdir(parents=True); os.chmod(self.dir, 0o500); self.addCleanup(os.chmod, self.dir, 0o700)
        if os.access(self.dir, os.W_OK): self.skipTest('running with privileges that ignore permissions')
        a = self.mk(); self.assertFalse(a.log('MHM-4002', 'falha de backup'))
        self.assertIn('ALERT.LOG INDISPONIVEL', self.err.getvalue()); self.assertIn('MHM-4002', self.err.getvalue())

class Failure(Base):
    def test_disk_full_never_raises_and_recovers_with_loss_report(self):
        a = self.mk(); a.log('MHM-4001', 'antes')
        real = os.write
        def boom(fd, data): raise OSError(errno.ENOSPC, 'No space left on device')
        with patch('alert_log.os.write', boom):
            self.assertFalse(a.log('MHM-4002', 'perdido 1')); self.assertFalse(a.log('MHM-4002', 'perdido 2'))
        self.assertIn('ALERT.LOG INDISPONIVEL', self.err.getvalue())
        self.clock[0] += 1; self.assertTrue(a.log('MHM-4001', 'depois'))
        rs = lines(self.path); self.assertEqual([r['code'] for r in rs][:1], ['MHM-4001']); rec = [r for r in rs if r['code'] == 'MHM-1005']
        self.assertEqual(len(rec), 1); self.assertEqual(rec[0]['f']['lost'], 2); self.assertEqual(rs[-1]['msg'], 'depois')

    def test_log_path_that_is_a_directory_falls_back(self):
        self.path.mkdir(parents=True); self.assertFalse(self.mk().log('MHM-4001', 'x')); self.assertIn('ALERT.LOG INDISPONIVEL', self.err.getvalue())

    def test_stderr_failure_is_swallowed(self):
        class Dead:
            def write(self, s): raise OSError('stderr fechado')
            def flush(self): raise OSError('stderr fechado')
        self.path.mkdir(parents=True); self.assertFalse(AlertLog(self.path, stderr=Dead()).log('MHM-4001', 'x'))

    def test_no_recursion_when_the_writer_logs_again(self):
        a = self.mk(); calls = []
        real = a._append
        def reentrant(*args, **kw):
            calls.append(1); a.log('MHM-4001', 'dentro do escritor')                                   # would recurse forever without the guard
            return real(*args, **kw)
        with patch.object(a, '_append', reentrant): a.log('MHM-4001', 'fora')
        self.assertEqual(len(calls), 1); self.assertEqual([r['msg'] for r in lines(self.path)], ['fora'])

    def test_lock_that_never_frees_does_not_block_forever(self):
        a = self.mk(lock_timeout=0.2)
        with patch.object(a, '_try_lock', return_value=False):
            import time; t = time.perf_counter(); self.assertFalse(a.log('MHM-4001', 'x')); self.assertLess(time.perf_counter() - t, 3)
        self.assertIn('ALERT.LOG INDISPONIVEL', self.err.getvalue())

    def test_fsync_only_for_warning_and_above(self):
        a = self.mk()
        with patch('alert_log.os.fsync') as fs:
            a.log('MHM-4001', 'info'); n_info = fs.call_count; a.log('MHM-4002', 'erro'); n_err = fs.call_count
        self.assertEqual(n_info, 0); self.assertGreaterEqual(n_err, 1)

class RateLimit(Base):
    def test_repeated_events_are_aggregated_and_counted(self):
        a = self.mk(rate_burst=5, rate_window=60)
        for _ in range(100): a.log('MHM-2002', 'entrada rejeitada na linha 7')
        self.assertEqual(len(lines(self.path)), 5)
        self.clock[0] += 61; a.log('MHM-2002', 'entrada rejeitada na linha 9'); last = lines(self.path)[-1]
        self.assertEqual(last['suppressed'], 95)                                                       # numbers differ, same template -> same bucket

    def test_critical_is_never_suppressed(self):
        a = self.mk(rate_burst=2)
        for i in range(50): a.log('MHM-3001', 'integridade falhou')
        self.assertEqual(len(lines(self.path)), 50)

    def test_errors_have_a_larger_budget_but_are_bounded(self):
        a = self.mk(rate_burst=2, error_burst=10)
        for _ in range(100): a.log('MHM-4002', 'backup falhou')
        self.assertEqual(len(lines(self.path)), 10)

    def test_different_events_do_not_share_a_bucket(self):
        a = self.mk(rate_burst=1); a.log('MHM-2002', 'a'); a.log('MHM-4003', 'b'); a.log('MHM-2002', 'c')
        self.assertEqual([r['code'] for r in lines(self.path)], ['MHM-2002', 'MHM-4003'])

    def test_flush_reports_pending_suppression_once(self):
        a = self.mk(rate_burst=1)
        for _ in range(4): a.log('MHM-2002', 'x')
        a.flush_suppressed(); a.flush_suppressed(); s = [r for r in lines(self.path) if r['code'] == 'MHM-1003']
        self.assertEqual(len(s), 1); self.assertEqual(s[0]['f']['suppressed'], 3); self.assertEqual(s[0]['f']['of'], 'MHM-2002')

WRITER = textwrap.dedent('''
    import sys; sys.path.insert(0, {root!r})
    import io
    from alert_log import AlertLog
    a = AlertLog({path!r}, max_bytes={mb}, backups=50, rate_burst=10**9, error_burst=10**9, stderr=io.StringIO())
    for i in range({n}): a.log('MHM-4001', 'proc {w} evento %d' % i, w={w}, i=i)
''')

class Concurrency(Base):
    def _run(self, workers, n, max_bytes):
        procs = [subprocess.Popen([sys.executable, '-c', WRITER.format(root=str(ROOT), path=str(self.path), mb=max_bytes, n=n, w=w)], stderr=subprocess.PIPE, text=True) for w in range(workers)]
        for p in procs: _, err = p.communicate(timeout=120); self.assertEqual(p.returncode, 0, err)

    def test_parallel_processes_never_interleave_or_lose_lines(self):
        self._run(6, 150, 10_000_000); rs = lines(self.path); self.assertEqual(len(rs), 900)
        self.assertEqual({(r['f']['w'], r['f']['i']) for r in rs}, {(w, i) for w in range(6) for i in range(150)})

    def test_parallel_processes_with_rotation_keep_every_event(self):
        self._run(4, 120, 3000)
        allr = [r for p in self.dir.glob('alert.log*') if not p.name.endswith('.lock') for r in lines(p)]
        self.assertEqual(len(allr), 480); self.assertEqual(len({(r['f']['w'], r['f']['i']) for r in allr}), 480)

class Session(Base):
    def test_start_and_end_are_logged_with_resources_and_marker_removed(self):
        a = self.mk(); a.start_session('cli'); markers = list((self.dir / 'sessions').glob('*.json')); self.assertEqual(len(markers), 1)
        a.end_session(); a.end_session()                                                                   # idempotent
        rs = lines(self.path); self.assertEqual([r['code'] for r in rs if r['code'] in ('MHM-1001', 'MHM-1002')], ['MHM-1001', 'MHM-1002'])
        start = next(r for r in rs if r['code'] == 'MHM-1001'); self.assertIn('python', start['f']); self.assertIn('sqlite', start['f']); self.assertNotIn('hostname', json.dumps(start))
        self.assertEqual(list((self.dir / 'sessions').glob('*.json')), [])

    def test_abnormal_end_of_previous_process_is_detected_once(self):
        code = textwrap.dedent(f'''
            import sys, os, io; sys.path.insert(0, {str(ROOT)!r})
            from alert_log import AlertLog
            a = AlertLog({str(self.path)!r}, stderr=io.StringIO()); a.start_session('gui'); os._exit(9)''')
        self.assertEqual(subprocess.run([sys.executable, '-c', code], timeout=60).returncode, 9)
        b = self.mk(); b.start_session('gui'); b.end_session()
        ab = [r for r in lines(self.path) if r['code'] == 'MHM-1004']; self.assertEqual(len(ab), 1); self.assertEqual(ab[0]['level'], 'WARNING'); self.assertEqual(ab[0]['f']['previous_component'], 'gui')
        c = self.mk(); c.start_session('gui'); c.end_session(); self.assertEqual(len([r for r in lines(self.path) if r['code'] == 'MHM-1004']), 1)   # marker was consumed

    def test_live_other_process_is_not_reported_as_abnormal(self):
        p = subprocess.Popen([sys.executable, '-c', textwrap.dedent(f'''
            import sys, io, time; sys.path.insert(0, {str(ROOT)!r})
            from alert_log import AlertLog
            a = AlertLog({str(self.path)!r}, stderr=io.StringIO()); a.start_session('gui'); print('ready', flush=True); time.sleep(30)''')], stdout=subprocess.PIPE, text=True)
        self.addCleanup(p.kill); self.assertEqual(p.stdout.readline().strip(), 'ready')
        b = self.mk(); b.start_session('cli'); b.end_session(); self.assertEqual([r for r in lines(self.path) if r['code'] == 'MHM-1004'], [])

class Unhandled(Base):
    def test_unhandled_exception_is_logged_without_source_or_locals_and_previous_hook_still_runs(self):
        code = textwrap.dedent(f'''
            import sys; sys.path.insert(0, {str(ROOT)!r})
            import io, alert_log
            alert_log.configure({str(self.path)!r}); alert_log.install_excepthooks()
            def f(segredo):
                raise RuntimeError('falha password=hunter2 em /home/maria/dados/onda.csv')
            f('VALOR-SENSIVEL-123')''')
        r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=60)
        self.assertNotEqual(r.returncode, 0); self.assertIn('RuntimeError', r.stderr)                      # the normal traceback still reaches stderr
        raw = self.path.read_text(); (rec,) = [json.loads(l) for l in raw.splitlines() if '"MHM-9001"' in l]
        self.assertEqual((rec['level'], rec['f']['exc']), ('CRITICAL', 'RuntimeError'))
        for leak in ('hunter2', 'maria', 'VALOR-SENSIVEL-123', 'raise RuntimeError'): self.assertNotIn(leak, raw)
        self.assertTrue(any('f' in fr for fr in rec['f']['frames']))

class Cli(Base):
    def test_summary_has_counts_only_and_check_detects_corruption(self):
        a = self.mk(); a.log('MHM-4001', 'segredo-na-mensagem'); a.log('MHM-4002', 'x')
        with open(self.path, 'a') as f: f.write('isto nao e json\n')
        out = subprocess.run([sys.executable, str(ROOT / 'alert_log.py'), '--dir', str(self.dir), 'summary'], capture_output=True, text=True, timeout=60); self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn('MHM-4001', out.stdout); self.assertNotIn('segredo-na-mensagem', out.stdout)
        chk = subprocess.run([sys.executable, str(ROOT / 'alert_log.py'), '--dir', str(self.dir), 'check'], capture_output=True, text=True, timeout=60); self.assertEqual(chk.returncode, 1); self.assertIn('1', chk.stdout)

    def test_default_directory_is_outside_the_repository(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('MHM_LOG_DIR', None); d = alert_log.log_dir().resolve()
        self.assertFalse(str(d).startswith(str(ROOT))); alert_log.reset()

if __name__ == '__main__': unittest.main()

class EntryPoints(Base):
    def test_cli_session_is_recorded_start_to_end_and_import_is_logged(self):
        wave = self.dir.parent / 'w.csv'; wave.write_text('value\n0\n1\n0\n-1\n'); env = {**os.environ, 'MHM_LOG_DIR': str(self.dir)}
        r = subprocess.run([sys.executable, str(ROOT / 'mhm.py'), str(wave), '--db', str(self.dir.parent / 'd.sqlite'), '--asset', 'A', '--point', 'H', '--fs', '4', '--unit', 'mm/s',
                            '--timestamp', '2026-11-25T12:00:00-03:00', '--synthetic', '--spectrum', str(self.dir.parent / 's.csv')], capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr); codes = [x['code'] for x in lines(self.dir / 'alert.log')]
        self.assertEqual(codes[0], 'MHM-1001'); self.assertIn('MHM-2001', codes); self.assertEqual(codes[-1], 'MHM-1002')

    def test_cli_failure_still_closes_the_session(self):
        env = {**os.environ, 'MHM_LOG_DIR': str(self.dir)}
        r = subprocess.run([sys.executable, str(ROOT / 'mhm.py'), str(self.dir.parent / 'nao-existe.csv'), '--db', str(self.dir.parent / 'd.sqlite'), '--asset', 'A', '--point', 'H', '--fs', '4', '--unit', 'mm/s',
                            '--timestamp', '2026-11-25T12:00:00-03:00', '--spectrum', str(self.dir.parent / 's.csv')], capture_output=True, text=True, env=env, timeout=60)
        self.assertNotEqual(r.returncode, 0); codes = [x['code'] for x in lines(self.dir / 'alert.log')]
        self.assertIn('MHM-2002', codes); self.assertEqual(codes[-1], 'MHM-1002'); self.assertNotIn('nao-existe', (self.dir / 'alert.log').read_text())

@unittest.skipUnless(os.environ.get('DISPLAY'), 'needs a display (run under xvfb-run)')
class TkHook(Base):
    def test_toplevel_child_window_opens_and_callback_errors_are_logged_once(self):
        import tkinter as tk
        root = tk.Tk(); self.addCleanup(root.destroy); alert_log.configure(self.path, stderr=self.err)
        child = tk.Toplevel(root)                                   # the central opens tools in Toplevels: this used to raise AttributeError
        self.assertTrue(alert_log.hook_tk_callbacks(child, 'gui')); self.assertFalse(alert_log.hook_tk_callbacks(root, 'gui'))   # installed once
        def boom(): raise RuntimeError('falha password=hunter2 em callback')
        root.after(1, boom); root.after(30, root.quit); old = sys.stderr; sys.stderr = io.StringIO()
        try: root.mainloop()
        finally: sys.stderr = old
        recs = [r for r in lines(self.path) if r['code'] == 'MHM-9001']; self.assertEqual(len(recs), 1); self.assertNotIn('hunter2', self.path.read_text()); alert_log.reset()

    def test_central_smoke_opens_every_tool_without_a_modal_error(self):
        r = subprocess.run([sys.executable, str(ROOT / 'suite.py'), '--gui-test', str(self.path.parent / 'g.json')], capture_output=True, text=True, timeout=40, env={**os.environ, 'MHM_LOG_DIR': str(self.dir)})
        self.assertEqual(r.returncode, 0, r.stderr[-500:])

class Docs(unittest.TestCase):
    def test_runbook_documents_every_event_code_and_privacy_rules(self):
        import vm_alert
        doc = (ROOT / 'docs' / 'ALERT_LOG_RUNBOOK.md').read_text(encoding='utf-8')
        for code in list(alert_log.CODES) + list(vm_alert.VM_CODES): self.assertIn(f'`{code}`', doc, code)
        for must in ('tail -F', 'MHM_LOG_DIR', 'hypothesis', 'observed', 'trilha de auditoria', 'Windows'): self.assertIn(must, doc)

    def test_logs_and_local_state_are_never_versioned(self):
        ignore = (ROOT / '.gitignore').read_text(encoding='utf-8')
        for pat in ('alert.log*', 'vm-alert.log*', 'vm-alert.state.json'): self.assertIn(pat, ignore)
