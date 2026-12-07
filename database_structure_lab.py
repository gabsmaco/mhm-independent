"""Offline structural inspection; no record decoding or customer values exported."""
import argparse
from collections import Counter
import json
from pathlib import Path

JET_SIGNATURE = b'Standard Jet DB'
RBM_SECTOR = 512  # analysis granularity, not an asserted on-disk record size


def jet_pages(stream):
    """Inspect page-boundary byte tags for recognized Jet header versions.

    Counts are structural observations, not a verified table/row catalog.
    A complete page alignment is necessary but not sufficient for integrity.
    """
    stream.seek(0)
    header = stream.read(24)
    if len(header) != 24 or header[4:19] != JET_SIGNATURE:
        return {'status': 'unrecognized'}
    version = int.from_bytes(header[20:24], 'little')
    page_size = {0: 2048, 1: 4096}.get(version)
    if page_size is None:
        return {'status': 'unsupported_version', 'version': version}
    stream.seek(0)
    tags = Counter()
    trailing = 0
    while True:
        page = stream.read(page_size)
        if not page:
            break
        if len(page) != page_size:
            trailing = len(page)
            break
        tags[format(page[0], '02x')] += 1
    return {'status': 'aligned' if not trailing else 'partial_page',
            'version': version, 'page_size': page_size,
            'pages': sum(tags.values()), 'trailing_bytes': trailing,
            'page_tags': dict(sorted(tags.items()))}


def compare_sectors(left, right, block_size=RBM_SECTOR):
    """Compare same-position blocks, including partial tails, without logging bytes.

    This is NOT a record comparison; moved blocks do not count as equal.
    """
    if not isinstance(block_size, int) or not 1 <= block_size <= 1048576:
        raise ValueError('invalid block size')
    left.seek(0)
    right.seek(0)
    counts = Counter(equal=0, changed=0, left_only=0, right_only=0)
    prefix = 0
    still_prefix = True
    while True:
        a, b = left.read(block_size), right.read(block_size)
        if not a and not b:
            break
        if not a:
            counts['right_only'] += 1
        elif not b:
            counts['left_only'] += 1
        elif a == b:
            counts['equal'] += 1
        else:
            counts['changed'] += 1
        if still_prefix:
            for x, y in zip(a, b):
                if x != y:
                    still_prefix = False
                    break
                prefix += 1
            if len(a) != len(b):
                still_prefix = False
    return {'block_size': block_size, 'shared_prefix_bytes': prefix, **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    j = sub.add_parser('jet'); j.add_argument('file', type=Path)
    c = sub.add_parser('compare'); c.add_argument('reference', type=Path); c.add_argument('candidate', type=Path)
    args = parser.parse_args()
    if args.mode == 'jet':
        with args.file.open('rb') as stream:
            result = jet_pages(stream)
    else:
        with args.reference.open('rb') as left, args.candidate.open('rb') as right:
            result = compare_sectors(left, right)
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
