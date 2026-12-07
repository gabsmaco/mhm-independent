"""Verify an offline wheelhouse against a separately trusted manifest."""
import argparse
from pathlib import Path
from release_manifest import create, verify, inventory


def check_layout(root):
    files = inventory(root)
    if any('/' in name or not name.endswith('.whl') for name in files):
        raise ValueError('Wheelhouse deve conter somente wheels na raiz')
    if not any(name.lower().startswith('numpy-') for name in files):
        raise ValueError('Wheel numpy ausente')


def prepare(root):
    check_layout(root)
    return create(root)


def validate(root):
    check_layout(root)
    return verify(root)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['create', 'verify'])
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    print(prepare(args.directory) if args.action == 'create' else validate(args.directory))
