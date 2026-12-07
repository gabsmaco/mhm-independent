"""Read-only Jet 3/4 page-directory triage; aggregate metadata only.
No field values, row bytes, object names, identifiers or paths are returned.
Not a database engine or encryption/password reader.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
from database_structure_lab import JET_SIGNATURE


def row_directory(page, version):
    """Count plausible row slots; deleted/overflow flags may coexist."""
    size, count_offset = {0: (2048, 8), 1: (4096, 12)}[version]
    if len(page) != size or page[0] != 1 or page[1] != 1:
        raise ValueError('not a complete data-page candidate')
    count = int.from_bytes(page[count_offset:count_offset+2], 'little')
    end = count_offset + 2 + 2*count
    if end > size:
        raise ValueError('directory exceeds page')
    stats = Counter(slots=count, ordinary=0, deleted_flag=0, overflow_flag=0,
                    unusual_flag=0, invalid_offsets=0, non_descending=0)
    previous = size
    for i in range(count):
        pos = count_offset + 2 + i*2
        raw = int.from_bytes(page[pos:pos+2], 'little')
        offset = raw & 0x1fff
        stats['deleted_flag'] += bool(raw & 0x8000)
        stats['overflow_flag'] += bool(raw & 0x4000)
        stats['unusual_flag'] += bool(raw & 0x2000)
        stats['ordinary'] += not bool(raw & 0xe000)
        stats['invalid_offsets'] += not (end <= offset < size)
        stats['non_descending'] += offset >= previous
        previous = offset
    return stats


def inspect_directory(stream):
    stream.seek(0)
    header = stream.read(24)
    if len(header) != 24 or header[4:19] != JET_SIGNATURE:
        return {'status': 'unrecognized'}
    version = int.from_bytes(header[20:24], 'little')
    size = {0: 2048, 1: 4096}.get(version)
    if size is None:
        return {'status': 'unsupported_version'}
    stream.seek(0)
    stats = Counter(pages=0, data_candidates=0, directories_parsed=0,
                    invalid_directories=0, partial_bytes=0, lval_candidates=0,
                    owner_tdef_candidates=0, owner_other=0, owner_out_of_range=0)
    owners = Counter()
    types = []
    while True:
        page = stream.read(size)
        if not page:
            break
        if len(page) != size:
            stats['partial_bytes'] = len(page)
            break
        stats['pages'] += 1
        types.append(page[0])
        if page[0] != 1:
            continue
        stats['data_candidates'] += 1
        if page[4:8] == b'LVAL':
            stats['lval_candidates'] += 1
            continue
        try:
            slots = row_directory(page, version)
        except ValueError:
            stats['invalid_directories'] += 1
            continue
        stats['directories_parsed'] += 1
        stats.update(slots)
        owners[int.from_bytes(page[4:8], 'little')] += 1
    for owner, count in owners.items():
        key = ('owner_out_of_range' if owner >= len(types) else
               'owner_tdef_candidates' if types[owner] == 2 else 'owner_other')
        stats[key] += count
    return {'status': 'structural_candidates_only', 'version': version,
            'counts': dict(stats)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    with args.file.open('rb') as stream:
        print(json.dumps(inspect_directory(stream), indent=2))


if __name__ == '__main__':
    main()
