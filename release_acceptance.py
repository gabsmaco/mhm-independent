"""Validate both acceptance reports before declaring a portable build ready."""
import argparse
import json
from pathlib import Path
from diagnostics import VERSION
from release_manifest import verify


def validate(root, core, gui, system='Windows'):
    count = verify(root)
    a, b = (json.loads(Path(p).read_text(encoding='utf-8')) for p in (core, gui))
    for report in (a, b):
        if report.get('version') != VERSION or report.get('status') != 'ok':
            raise ValueError('Aceite falhou ou pertence a outra versao')
    bench = a.get('benchmark', {})
    if (bench.get('system') != system or bench.get('synthetic') is not True
            or bench.get('records') != 3 or bench.get('samples_per_record') != 1024):
        raise ValueError('Aceite do nucleo incompatível')
    if b.get('check') != 'gui_mapped' or b.get('synthetic') is not True or b.get('system') != system:
        raise ValueError('Aceite grafico incompatível')
    return count


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root'); p.add_argument('core'); p.add_argument('gui')
    a = p.parse_args()
    print('Arquivos verificados:', validate(a.root, a.core, a.gui))
