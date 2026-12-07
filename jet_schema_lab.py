"""Read-only Jet 3 table-definition candidates; returns aggregate schema counts only."""
import argparse
import json
from collections import Counter
from pathlib import Path
from database_structure_lab import JET_SIGNATURE

PAGE = 2048
MAX_CHAIN = 128
TYPES = {1:'boolean', 2:'byte', 3:'int16', 4:'int32', 5:'currency',
         6:'float32', 7:'float64', 8:'datetime', 9:'binary', 10:'text',
         11:'ole', 12:'memo', 15:'guid', 16:'numeric'}


def uint(data, offset, size=4):
    return int.from_bytes(data[offset:offset+size], 'little')


def definition(pages, root):
    """Read bounded TDEF chain (pages maps page numbers to complete TDEF pages)."""
    chunks = []
    seen = set()
    pos = root
    while pos:
        if pos in seen or pos not in pages or len(seen) >= MAX_CHAIN:
            raise ValueError('invalid definition chain')
        page = pages[pos]
        if len(page) != PAGE or page[:2] != b'\x02\x01':
            raise ValueError('invalid definition page')
        chunks.append(page if not seen else page[8:])
        seen.add(pos)
        pos = uint(page, 4)
    if not chunks:
        raise ValueError('empty definition')
    data = b''.join(chunks)
    length = uint(data, 8)
    if not 35 <= length <= len(data):
        raise ValueError('invalid declared length')
    rows = uint(data, 12)
    kind = data[20]
    maximum, variable, columns = (uint(data, i, 2) for i in (21, 23, 25))
    indexes, real = uint(data, 27), uint(data, 31)
    start = 43 + real * 8
    end = start + columns * 18
    if kind not in (0x4e, 0x53) or not (columns <= maximum and variable <= maximum):
        raise ValueError('invalid table header')
    if end > min(len(data), length + 8):
        raise ValueError('column directory outside definition')
    types = Counter(TYPES.get(data[start + i*18], 'unknown') for i in range(columns))
    return {'kind': 'user' if kind == 0x4e else 'system', 'declared_rows': rows,
            'columns': columns, 'variable_slots': variable, 'logical_indexes': indexes,
            'physical_indexes': real, 'chain_pages': len(seen), 'types': dict(types)}


def inspect_schema(stream):
    stream.seek(0)
    header = stream.read(24)
    if len(header) != 24 or header[4:19] != JET_SIGNATURE:
        return {'status':'unrecognized'}
    if uint(header,20) != 0:
        return {'status':'unsupported_version'}
    stream.seek(0)
    pages = {}
    owners = Counter()
    stats = Counter(pages=0, partial_bytes=0, tdef_pages=0, root_candidates=0,
                    valid_definitions=0, rejected_definitions=0, user=0, system=0,
                    columns=0, variable_slots=0, logical_indexes=0, physical_indexes=0,
                    declared_rows=0, multi_page_definitions=0, owner_pages_matched=0,
                    owner_pages_unmatched=0, unclassified_tdef_pages=0)
    while True:
        page = stream.read(PAGE)
        if not page:
            break
        if len(page) != PAGE:
            stats['partial_bytes'] = len(page)
            break
        i = stats['pages']
        stats['pages'] += 1
        if page[:2] == b'\x02\x01' and i:
            pages[i] = page
        elif page[:2] == b'\x01\x01' and page[4:8] != b'LVAL':
            owners[uint(page,4)] += 1
    stats['tdef_pages'] = len(pages)
    children = {uint(p,4) for p in pages.values()} - {0}
    roots = set(pages) - children
    stats['root_candidates'] = len(roots)
    types = Counter()
    covered = set()
    for root in sorted(roots):
        try:
            info = definition(pages, root)
        except ValueError:
            stats['rejected_definitions'] += 1
            continue
        stats['valid_definitions'] += 1
        stats[info['kind']] += 1
        for k in ('columns','variable_slots','logical_indexes','physical_indexes','declared_rows'):
            stats[k] += info[k]
        stats['multi_page_definitions'] += info['chain_pages'] > 1
        stats['owner_pages_matched'] += owners[root]
        types.update(info['types'])
        pos = root
        while pos and pos not in covered:
            covered.add(pos)
            pos = uint(pages[pos],4)
    stats['owner_pages_unmatched'] = sum(owners.values()) - stats['owner_pages_matched']
    stats['unclassified_tdef_pages'] = len(set(pages) - covered)
    return {'status':'structural_candidates_only', 'counts':dict(stats), 'column_types':dict(types)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file', type=Path)
    a = p.parse_args()
    with a.file.open('rb') as f:
        print(json.dumps(inspect_schema(f), indent=2))

if __name__ == '__main__':
    main()
