"""pytest: keep test runs from writing to the developer's real ALERT.LOG (see docs/ALERT_LOG_RUNBOOK.md).
Plain `python -m unittest` does not load this file: set MHM_LOG_DIR yourself if you care."""
import atexit, os, shutil, tempfile

_LOGS = tempfile.mkdtemp(prefix='mhm-test-logs-')
os.environ['MHM_LOG_DIR'] = _LOGS
atexit.register(shutil.rmtree, _LOGS, ignore_errors=True)


# A modal Tk dialog opened during a test blocks pytest forever (nobody can click it). Fail fast instead.
# Tests that exercise dialogs patch these names themselves (unittest.mock overrides this).
import pytest


@pytest.fixture(autouse=True)
def _no_blocking_modal_dialogs(monkeypatch):
    try:
        from tkinter import messagebox
    except ImportError:                                          # headless Python without Tk
        return
    def refuse(name):
        def _(*args, **kwargs): raise RuntimeError(f'modal dialog tkinter.messagebox.{name}{args[:2]!r} opened during a test (it would block forever)')
        return _
    for name in ('showinfo', 'showwarning', 'showerror', 'askquestion', 'askokcancel', 'askyesno', 'askyesnocancel', 'askretrycancel'):
        monkeypatch.setattr(messagebox, name, refuse(name))
