"""Offline synthetic acceptance check, usable from the frozen desktop executable."""
import json
import platform
from pathlib import Path
from diagnostics import VERSION
from benchmark import run

def check():
    result = run(1024, 3)
    return {'version': VERSION, 'status': 'ok', 'benchmark': result}

def write_report(destination):
    result = check()
    with Path(destination).open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
    return result


def write_gui_report(destination, launch):
    path = Path(destination)
    if path.exists():
        raise FileExistsError(path)
    launch()
    result = {'version': VERSION, 'status': 'ok', 'check': 'gui_mapped', 'system': platform.system(), 'synthetic': True}
    with path.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
    return result
