"""Manifesto de integridade de distribuição offline (não é assinatura digital)."""
import argparse
import hashlib
import json
from pathlib import Path

NAME = 'SHA256SUMS.json'

def inventory(root):
    root = Path(root)
    if not root.is_dir() or root.is_symlink():
        raise ValueError('Diretorio invalido')
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('Link simbolico nao permitido')
        if path.is_file() and path != root / NAME:
            digest = hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(chunk)
            result[path.relative_to(root).as_posix()] = digest.hexdigest()
    if not result:
        raise ValueError('Distribuicao vazia')
    return result

def create(root):
    root = Path(root)
    data = inventory(root)
    with (root / NAME).open('x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2, sort_keys=True)
    return data

def verify(root):
    root = Path(root)
    actual = inventory(root)
    expected = json.loads((root / NAME).read_text(encoding='utf-8'))
    if actual != expected:
        raise ValueError('Distribuicao divergente: arquivo ausente, extra ou alterado')
    return len(actual)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['create', 'verify'])
    parser.add_argument('directory')
    args = parser.parse_args()
    print(len(create(args.directory)) if args.action == 'create' else verify(args.directory))
