"""vm-alert.log: signals from the DEVELOPMENT VM (not part of the distributable product).

Reads the systemd journal (read-only, no shell) and records what was OBSERVED separately from what is only a HYPOTHESIS:
  basis=observed    a message literally present in the journal (counted; first/last timestamp; never the raw line)
  basis=hypothesis  an explanation compatible with the observations, explicitly NOT PROVEN, with how to confirm it
Raw journal lines are never stored: they carry host names, user names and client IP addresses.
Usage:  python vm_alert.py scan [--prev-boot -1] [--cur-boot 0] [--dry-run]     python vm_alert.py snapshot
"""
import argparse, contextlib, hashlib, json, os, re, subprocess, sys
from pathlib import Path
import alert_log

VM_CODES = {
    'VM-1001': ('WARNING', 'UNCLEAN_SHUTDOWN_EVIDENCE_AT_MOUNT'), 'VM-1002': ('WARNING', 'PREVIOUS_BOOT_NO_SHUTDOWN_MARKER'),
    'VM-2001': ('CRITICAL', 'OOM_OBSERVED'), 'VM-2002': ('ERROR', 'HUNG_TASK_OBSERVED'), 'VM-2003': ('ERROR', 'LOCKUP_OBSERVED'),
    'VM-2004': ('ERROR', 'DISK_IO_ERROR_OBSERVED'), 'VM-2005': ('INFO', 'VIRTUAL_FLOPPY_IO_NOISE'), 'VM-2006': ('CRITICAL', 'KERNEL_PANIC_OBSERVED'),
    'VM-3002': ('WARNING', 'CLOCK_OR_TIMER_DELAY_OBSERVED'),
    'VM-4001': ('WARNING', 'SSH_DROP_OBSERVED'),
    'VM-5001': ('WARNING', 'HYPOTHESIS_ABRUPT_END_HOST_LEVEL'), 'VM-5002': ('INFO', 'HYPOTHESIS_HOST_SCHEDULING_DELAY'),
    'VM-6001': ('INFO', 'RESOURCE_SNAPSHOT'), 'VM-6002': ('WARNING', 'RESOURCE_LOW'),
}

# code, message, regex (case-insensitive). The message states only what the pattern literally means.
RULES = [
    ('VM-1001', 'o filesystem exigiu recuperacao ao montar (inodes orfaos / journal): evidencia de encerramento nao limpo', r'EXT4-fs \(\w+\): (?:INFO: recovery required|orphan cleanup|\d+ orphan inodes? deleted|recovery complete)'),
    ('VM-2001', 'mensagem de falta de memoria / processo morto pelo kernel', r'out of memory|oom-kill|oom_reaper|killed process \d+'),
    ('VM-2002', 'tarefa bloqueada por mais de 120 s segundo o kernel', r'blocked for more than \d+ seconds'),
    ('VM-2003', 'mensagem de lockup/stall de CPU do kernel', r'soft lockup|hard lockup|rcu_sched self-detected stall|rcu: INFO: rcu_sched detected stalls'),
    ('VM-2006', 'kernel panic ou oops', r'kernel panic|\bOops:|BUG: unable to handle'),
    ('VM-2004', 'erro de I/O em disco real', r'I/O error, dev (?!fd\d)\w+|EXT4-fs error|Buffer I/O error'),
    ('VM-2005', 'erro de leitura do disquete virtual (ruido conhecido, sem relacao com o disco de dados)', r'I/O error, dev fd\d'),
    ('VM-3002', 'aviso de relogio/timer do kernel; a causa NAO esta provada por esta mensagem', r'clocksource: Long readout interval|hrtimer: interrupt took|clocksource: .*unstable|time went backwards|NMI watchdog'),
    ('VM-4001', 'desconexao SSH anormal (timeout, reset ou pipe quebrado)', r'sshd\[\d+\]: .*(?:timeout, client not responding|connection reset by peer|broken pipe|timed out|connection closed by .*\[preauth\]|kex_exchange_identification)'),
]
_RULES = [(c, m, re.compile(p, re.I)) for c, m, p in RULES]
# Only systemd's own shutdown messages, and only near the END of a boot's journal. A daemon saying "shutting down..."
# mid-boot (ModemManager does) is not a system shutdown: that false positive hid the real incident evidence.
_SHUTDOWN = re.compile(r'systemd-shutdown\[\d+\]:|systemd-journald\[\d+\]: Journal stopped|systemd\[1\]: (?:Shutting down\.|Reached target (?:Power-Off|Reboot|System Shutdown))', re.I)
SHUTDOWN_TAIL_LINES = 200
_TS = re.compile(r'^(\d{4}-\d\d-\d\dT\S+)')
GUEST_CAUSES = {'VM-2001', 'VM-2002', 'VM-2003', 'VM-2004', 'VM-2006'}
CONFIRM_H1 = 'VBox.log no host (pausa/suspensao/reset da VM), energia e suspensao do host, sar a 1 min na VM'
CONFIRM_H2 = 'VBox.log e carga do host no mesmo intervalo; steal em sar'


def parse_journal(text):
    counts, first, last, lines = {}, {}, {}, 0
    rows = [l for l in text.splitlines() if l.strip()]
    marker = any(_SHUTDOWN.search(l) for l in rows[-SHUTDOWN_TAIL_LINES:])
    last_line_ts = None
    for line in rows:
        lines += 1; m = _TS.match(line); ts = m.group(1) if m else None; last_line_ts = ts or last_line_ts
        for code, _msg, rx in _RULES:
            if rx.search(line):
                counts[code] = counts.get(code, 0) + 1; first.setdefault(code, ts); last[code] = ts or last.get(code)
                if code == 'VM-2004': break                      # a disk error is not also floppy noise
    msgs = {c: m for c, m, _ in _RULES}
    findings = [{'code': c, 'level': VM_CODES[c][0], 'msg': msgs[c], 'basis': 'observed', 'count': n, 'first': first[c], 'last': last[c]} for c, n in sorted(counts.items())]
    return {'findings': findings, 'shutdown_marker': marker, 'lines': lines, 'first': next((first[c] for c in sorted(first) if first[c]), None), 'last': last_line_ts}


def analyze(prev_text, cur_text):
    prev, cur = parse_journal(prev_text or ''), parse_journal(cur_text or ''); findings = list(prev['findings']) + list(cur['findings'])
    codes_prev = {f['code'] for f in prev['findings']}
    if prev['lines'] and not prev['shutdown_marker']:
        findings.append({'code': 'VM-1002', 'level': 'WARNING', 'basis': 'observed', 'count': 1, 'first': prev['last'], 'last': prev['last'],
                         'msg': 'o journal do boot anterior termina sem marcador de desligamento (first = horario da ultima entrada do journal)'})
        if not (codes_prev & GUEST_CAUSES):
            findings.append({'code': 'VM-5001', 'level': 'WARNING', 'basis': 'hypothesis', 'count': 1, 'first': prev['last'], 'last': prev['last'], 'confirm': CONFIRM_H1,
                             'msg': 'HIPOTESE NAO COMPROVADA: interrupcao abrupta sem causa registrada no guest (sem OOM, hung task, lockup, panic ou erro de disco); compativel com pausa, suspensao ou reset aplicado pelo host/hipervisor'})
    if 'VM-3002' in codes_prev | {f['code'] for f in cur['findings']}:
        findings.append({'code': 'VM-5002', 'level': 'INFO', 'basis': 'hypothesis', 'count': 1, 'first': None, 'last': None, 'confirm': CONFIRM_H2,
                         'msg': 'HIPOTESE NAO COMPROVADA: os avisos de relogio/timer sao compativeis com a vCPU ter ficado sem executar por um tempo no host'})
    return {'findings': sorted(findings, key=lambda f: (f['code'], str(f['first'])))}


def _state_path(d): return Path(d) / 'vm-alert.state.json'

def record(result, log, boot, state_dir):
    """Write findings to the VM log once per (boot, finding). Returns how many were written now."""
    path = _state_path(state_dir)
    try: seen = set(json.loads(path.read_text(encoding='utf-8')))
    except (OSError, ValueError): seen = set()
    written = 0
    for f in result['findings']:
        key = hashlib.sha256(f'{boot}|{f["code"]}|{f["first"]}|{f["count"]}'.encode()).hexdigest()[:20]
        if key in seen: continue
        if log.log(f['code'], f['msg'], level=f['level'], basis=f['basis'], count=f['count'], first=f['first'], last=f['last'], confirm=f.get('confirm')):
            seen.add(key); written += 1
    with contextlib.suppress(OSError):
        Path(state_dir).mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix('.tmp'); fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as fh: json.dump(sorted(seen)[-2000:], fh)
        os.replace(tmp, path)
    return written


def snapshot(log, paths):
    snap = alert_log.resource_snapshot(paths); low = alert_log.resource_state(snap) != 'ok'
    return log.log('VM-6002' if low else 'VM-6001', 'recursos da VM (valores medidos agora)', basis='observed', **snap)


def read_journal(boot):
    if not isinstance(boot, str) or not re.fullmatch(r'-?\d{1,3}', boot): raise ValueError('boot deve ser um inteiro como -1 ou 0')
    try: r = subprocess.run(['journalctl', '-b', boot, '--no-pager', '-q', '-o', 'short-iso'], capture_output=True, text=True, errors='replace', timeout=60)
    except (OSError, subprocess.SubprocessError): return None
    return r.stdout if r.returncode == 0 else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0]); sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('scan'); s.add_argument('--prev-boot', default='-1'); s.add_argument('--cur-boot', default='0'); s.add_argument('--prev-file'); s.add_argument('--cur-file'); s.add_argument('--dry-run', action='store_true')
    sub.add_parser('snapshot'); a = ap.parse_args(argv)
    log = alert_log.open_log('vm-alert.log', codes=VM_CODES, component='vm')
    if a.cmd == 'snapshot': print('registrado' if snapshot(log, [alert_log.log_dir(), '/']) else 'nao registrado'); return 0
    prev = Path(a.prev_file).read_text(encoding='utf-8', errors='replace') if a.prev_file else read_journal(a.prev_boot)
    cur = Path(a.cur_file).read_text(encoding='utf-8', errors='replace') if a.cur_file else read_journal(a.cur_boot)
    if prev is None or cur is None: print('journal indisponivel (sem journalctl, sem permissao ou boot inexistente)', file=sys.stderr); return 2
    res = analyze(prev, cur)
    for f in res['findings']: print(f"[{f['basis']}] {f['code']} {f['level']}: {f['msg']} (n={f['count']} {f['first'] or ''})")
    if not res['findings']: print('nenhum sinal encontrado')
    if not a.dry_run: print(f"registrados agora: {record(res, log, a.prev_boot, alert_log.log_dir())}")
    return 0


if __name__ == '__main__': sys.exit(main())
