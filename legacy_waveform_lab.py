"""Read-only experimental WFV/TTT/RBM probes. No physical calibration inferred."""
import argparse
import json
import math
import struct
from collections import Counter
from pathlib import Path

import numpy as np

MAX_BYTES = 16 * 1024 * 1024


def read_bounded(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError('Regular file required')
    with p.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('File exceeds laboratory limit')
    return data


def counts(data, endian):
    """Explicit hypothesis: entire byte stream is signed 16-bit words."""
    if endian not in ('little', 'big') or len(data) < 4 or len(data) % 2:
        raise ValueError('Invalid candidate word layout')
    return np.frombuffer(data, dtype='<i2' if endian == 'little' else '>i2').astype(np.int32)


def wfv_profile(data, window_bytes=8192):
    if len(data) > MAX_BYTES or len(data) < 4 or len(data) % 2:
        raise ValueError('Invalid WFV candidate length')
    if not isinstance(window_bytes, int) or window_bytes < 4 or window_bytes % 2:
        raise ValueError('Window must be even and at least four bytes')
    votes = Counter({'little': 0, 'big': 0, 'inconclusive': 0})
    for start in range(0, len(data), window_bytes):
        part = data[start:start+window_bytes]
        if len(part) < 4:
            votes['inconclusive'] += 1
            continue
        le, be = (int(np.abs(np.diff(counts(part, order))).sum(dtype=np.int64)) for order in ('little', 'big'))
        vote = 'little' if be >= 4*max(1, le) else 'big' if le >= 4*max(1, be) else 'inconclusive'
        votes[vote] += 1
    choice = 'inconclusive'
    for order, other in (('little', 'big'), ('big', 'little')):
        if votes[order] and not votes[other] and votes[order]*5 >= sum(votes.values())*4:
            choice = order
    return {'status': 'candidate_only', 'word_count': len(data)//2, 'window_votes': dict(votes),
            'byte_order_candidate': choice}


def ttt_profile(data, word_count):
    """Observed candidate layout: 8-byte prefix, pairs of uint32 LE.
    First word of each pair may be an index into the WFV word stream.
    The second word and header float have no verified physical meaning.
    """
    if not isinstance(word_count, int) or word_count < 2 or len(data) > MAX_BYTES:
        raise ValueError('Invalid candidate dimensions')
    if len(data) < 24 or (len(data)-8) % 8:
        raise ValueError('Invalid TTT candidate length')
    marker, scalar = struct.unpack_from('<If', data)
    pairs = np.frombuffer(data, dtype='<u4', offset=8).reshape(-1, 2)
    indices = pairs[:, 0].astype(np.int64)
    increasing = bool(np.all(np.diff(indices) > 0))
    in_range = bool(np.all(indices < word_count))
    scalar_ok = math.isfinite(scalar) and scalar > 0
    return {'status': 'candidate_only', 'pair_count': len(pairs),
            'prefix_marker_matches_examples': marker == 0x4c0583b0,
            'positive_finite_header_scalar': scalar_ok,
            'starts_at_zero': bool(indices[0] == 0), 'strictly_increasing': increasing,
            'within_word_count': in_range,
            'layout_consistent': bool(marker == 0x4c0583b0 and scalar_ok and indices[0] == 0 and increasing and in_range)}


def rbm_header_profile(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError('Regular file required')
    with p.open('rb') as stream:
        prefix = stream.read(512)
        stream.seek(0, 2)
        size = stream.tell()
    return {'status': 'candidate_only', 'aligned_512': size % 512 == 0,
            'complete_header_candidate': len(prefix) == 512,
            'mt400_at_offset28': prefix[28:34] == b'MT4.00'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file', type=Path)
    p.add_argument('--ttt', type=Path)
    a = p.parse_args()
    if a.file.suffix.lower() == '.rbm':
        if a.ttt:
            p.error('TTT applies only to WFV')
        result = rbm_header_profile(a.file)
    elif a.file.suffix.lower() == '.wfv':
        result = wfv_profile(read_bounded(a.file))
        if a.ttt:
            result['ttt'] = ttt_profile(read_bounded(a.ttt), result['word_count'])
    else:
        p.error('Expected WFV or RBM')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
