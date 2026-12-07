"""vm-alert.log: dev-VM signals from the journal. Observed facts and hypotheses are labelled apart; no raw lines, IPs or user names are stored."""
import io, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import alert_log, vm_alert

ROOT = Path(__file__).resolve().parent
PREV_NO_SHUTDOWN = """2026-12-07T15:26:14+0000 mhm-dev kernel: I/O error, dev fd0, sector 0 op 0x0:(READ) flags 0x0
2026-12-07T15:52:34+0000 mhm-dev kernel: clocksource: Long readout interval, skipping watchdog check: cs_nsec: 2448332269
2026-12-07T16:15:40+0000 mhm-dev kernel: hrtimer: interrupt took 17776885 ns
2026-12-07T16:17:01+0000 mhm-dev CRON[12246]: pam_unix(cron:session): session opened for user root(uid=0) by root(uid=0)
"""
CUR_RECOVERY = """2026-12-07T16:52:37+0000 mhm-dev kernel: EXT4-fs (sda1): INFO: recovery required on readonly filesystem
2026-12-07T16:52:37+0000 mhm-dev kernel: EXT4-fs (sda1): orphan cleanup on readonly fs
2026-12-07T16:52:37+0000 mhm-dev kernel: EXT4-fs (sda1): 6 orphan inodes deleted
2026-12-07T16:52:37+0000 mhm-dev kernel: EXT4-fs (sda1): recovery complete
"""
PREV_CLEAN = PREV_NO_SHUTDOWN.replace('clocksource: Long readout interval', 'x').replace('hrtimer: interrupt took', 'y') + "2026-12-07T16:17:30+0000 mhm-dev systemd-shutdown[1]: Syncing filesystems and block devices.\n"
OOM = "2026-12-07T16:10:00+0000 mhm-dev kernel: Out of memory: Killed process 4242 (python) total-vm:9000000kB\n"
HUNG = "2026-12-07T16:11:00+0000 mhm-dev kernel: INFO: task jbd2/sda1-8:300 blocked for more than 120 seconds.\n"
SSH = ("2026-12-07T16:12:00+0000 mhm-dev sshd[900]: packet_write_wait: Connection to 203.0.113.77 port 22: Broken pipe\n"
       "2026-12-07T16:13:00+0000 mhm-dev sshd[901]: Timeout, client not responding from 203.0.113.77 port 51234 user maria\n")
DISKERR = "2026-12-07T16:14:00+0000 mhm-dev kernel: I/O error, dev sda, sector 123 op 0x1:(WRITE)\n"

def by_code(res): return {f['code']: f for f in res['findings']}

class Parse(unittest.TestCase):
    def test_every_signal_is_classified_as_observed(self):
        res = vm_alert.parse_journal(PREV_NO_SHUTDOWN + OOM + HUNG + SSH + DISKERR + CUR_RECOVERY); c = by_code(res)
        for code in ('VM-1001', 'VM-2001', 'VM-2002', 'VM-2004', 'VM-2005', 'VM-3002', 'VM-4001'): self.assertIn(code, c, code)
        self.assertTrue(all(f['basis'] == 'observed' for f in res['findings']))
        self.assertEqual(c['VM-4001']['count'], 2); self.assertEqual(c['VM-2005']['level'], 'INFO'); self.assertEqual(c['VM-2004']['level'], 'ERROR')   # fd0 is known virtual-floppy noise; sda is not
        self.assertEqual(c['VM-2001']['first'], '2026-12-07T16:10:00+0000')

    def test_shutdown_marker_detection(self):
        self.assertFalse(vm_alert.parse_journal(PREV_NO_SHUTDOWN)['shutdown_marker']); self.assertTrue(vm_alert.parse_journal(PREV_CLEAN)['shutdown_marker'])

    def test_clean_journal_has_no_findings(self): self.assertEqual(vm_alert.parse_journal('2026-12-07T10:00:00+0000 h systemd[1]: Started Foo.\n')['findings'], [])

class ShutdownMarkerRegression(unittest.TestCase):
    MODEM = "2026-12-07T15:35:31+0000 mhm-dev ModemManager[971]: <msg> caught signal, shutting down...\n"
    def test_a_daemon_saying_shutting_down_is_not_a_system_shutdown(self):
        res = vm_alert.analyze(self.MODEM + PREV_NO_SHUTDOWN, CUR_RECOVERY); c = by_code(res)
        self.assertIn('VM-1002', c); self.assertIn('VM-5001', c)                                   # the real incident shape must still be flagged

    def test_vm_1002_carries_the_time_of_the_last_journal_line_not_the_last_matched_rule(self):
        f = by_code(vm_alert.analyze(PREV_NO_SHUTDOWN, CUR_RECOVERY))['VM-1002']; self.assertEqual(f['first'], '2026-12-07T16:17:01+0000')

    def test_real_systemd_shutdown_at_the_end_counts(self):
        self.assertTrue(vm_alert.parse_journal(PREV_NO_SHUTDOWN + "2026-12-07T16:17:30+0000 mhm-dev systemd[1]: Reached target Reboot.\n")['shutdown_marker'])

    def test_a_marker_far_from_the_end_does_not_count(self):
        filler = ''.join(f'2026-12-07T16:00:{i % 60:02d}+0000 mhm-dev app[1]: linha {i}\n' for i in range(vm_alert.SHUTDOWN_TAIL_LINES + 50))
        self.assertFalse(vm_alert.parse_journal("2026-12-07T10:00:00+0000 mhm-dev systemd-shutdown[1]: Syncing.\n" + filler)['shutdown_marker'])

class Analyze(unittest.TestCase):
    def test_abrupt_end_without_guest_cause_yields_labelled_hypothesis_and_observed_boot_fact(self):
        res = vm_alert.analyze(PREV_NO_SHUTDOWN, CUR_RECOVERY); c = by_code(res)
        self.assertEqual(c['VM-1002']['basis'], 'observed'); self.assertEqual(c['VM-1001']['basis'], 'observed')
        h = c['VM-5001']; self.assertEqual(h['basis'], 'hypothesis'); self.assertIn('NAO COMPROVADA', h['msg']); self.assertIn('VBox.log', h['confirm'])
        self.assertIn('VM-3002', c)                                                                                    # the scheduling-delay messages were observed

    def test_no_hypothesis_when_a_guest_cause_was_observed(self):
        self.assertNotIn('VM-5001', by_code(vm_alert.analyze(PREV_NO_SHUTDOWN + OOM, CUR_RECOVERY)))
        self.assertNotIn('VM-5001', by_code(vm_alert.analyze(PREV_NO_SHUTDOWN + HUNG, CUR_RECOVERY)))

    def test_clean_shutdown_is_not_flagged(self):
        c = by_code(vm_alert.analyze(PREV_CLEAN, '2026-12-07T17:00:00+0000 h systemd[1]: Started Foo.\n')); self.assertNotIn('VM-1002', c); self.assertNotIn('VM-5001', c)

class Record(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.dir = Path(t.name)
        self.log = alert_log.AlertLog(self.dir / 'vm-alert.log', codes=vm_alert.VM_CODES, component='vm', stderr=io.StringIO())
    def lines(self): return [json.loads(l) for l in (self.dir / 'vm-alert.log').read_text().splitlines()]

    def test_records_to_the_vm_log_only_with_basis_and_no_raw_data(self):
        res = vm_alert.analyze(PREV_NO_SHUTDOWN + SSH, CUR_RECOVERY); n = vm_alert.record(res, self.log, boot='-1', state_dir=self.dir)
        self.assertEqual(n, len(res['findings'])); raw = (self.dir / 'vm-alert.log').read_text()
        for leak in ('203.0.113.77', 'maria', 'pam_unix', 'sector 0'): self.assertNotIn(leak, raw)
        self.assertEqual({r['f']['basis'] for r in self.lines()}, {'observed', 'hypothesis'}); self.assertFalse((self.dir / 'alert.log').exists())
        self.assertTrue(all(r['code'].startswith('VM-') for r in self.lines()))

    def test_scanning_the_same_boot_twice_does_not_duplicate(self):
        res = vm_alert.analyze(PREV_NO_SHUTDOWN, CUR_RECOVERY)
        a = vm_alert.record(res, self.log, boot='-1', state_dir=self.dir); b = vm_alert.record(res, self.log, boot='-1', state_dir=self.dir)
        self.assertGreater(a, 0); self.assertEqual(b, 0); self.assertEqual(len(self.lines()), a)

    def test_resource_snapshot_levels(self):
        low = type('U', (), {'total': 100 * 2**30, 'used': 99 * 2**30, 'free': 2**30})()
        with patch('alert_log.shutil.disk_usage', return_value=low): vm_alert.snapshot(self.log, [self.dir])
        ok = type('U', (), {'total': 100 * 2**30, 'used': 10 * 2**30, 'free': 90 * 2**30})()
        with patch('alert_log.shutil.disk_usage', return_value=ok): vm_alert.snapshot(self.log, [self.dir])
        r = self.lines(); self.assertEqual([x['code'] for x in r], ['VM-6002', 'VM-6001']); self.assertEqual(r[0]['level'], 'WARNING')

class Journal(unittest.TestCase):
    def test_journalctl_is_called_without_a_shell(self):
        with patch('vm_alert.subprocess.run', return_value=subprocess.CompletedProcess([], 0, stdout='x', stderr='')) as run:
            self.assertEqual(vm_alert.read_journal('-1'), 'x')
        args, kw = run.call_args; self.assertIsInstance(args[0], list); self.assertFalse(kw.get('shell')); self.assertIn('--no-pager', args[0]); self.assertIn('-1', args[0]); self.assertGreater(kw['timeout'], 0)

    def test_unavailable_journal_is_reported_not_raised(self):
        with patch('vm_alert.subprocess.run', side_effect=FileNotFoundError('journalctl')): self.assertIsNone(vm_alert.read_journal('0'))

    def test_boot_argument_is_validated(self):
        for bad in ('--output=x', '1; rm -rf /', '', 'abc'): self.assertRaises(ValueError, vm_alert.read_journal, bad)

class Cli(unittest.TestCase):
    def test_scan_from_files_dry_run_and_record(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'prev.txt'; c = Path(d) / 'cur.txt'; p.write_text(PREV_NO_SHUTDOWN); c.write_text(CUR_RECOVERY); env = {**os.environ, 'MHM_LOG_DIR': str(Path(d) / 'logs')}
            dry = subprocess.run([sys.executable, str(ROOT / 'vm_alert.py'), 'scan', '--prev-file', str(p), '--cur-file', str(c), '--dry-run'], capture_output=True, text=True, env=env, timeout=60)
            self.assertEqual(dry.returncode, 0, dry.stderr); self.assertIn('VM-1002', dry.stdout); self.assertFalse((Path(d) / 'logs' / 'vm-alert.log').exists())
            rec = subprocess.run([sys.executable, str(ROOT / 'vm_alert.py'), 'scan', '--prev-file', str(p), '--cur-file', str(c)], capture_output=True, text=True, env=env, timeout=60)
            self.assertEqual(rec.returncode, 0, rec.stderr); self.assertTrue((Path(d) / 'logs' / 'vm-alert.log').exists())

if __name__ == '__main__': unittest.main()
