"""Read-only format triage, not a validated RBM/WFV decoder.
No names, paths, raw samples or digests in returned reports.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from collections import Counter

EXTENSIONS = frozenset(('.rbm', '.dbz', '.mdb', '.wfv', '.ttt', '.orb', '.ore', '._rb', '._re', '.env'))


def waveform_probe(data):
    """Compare roughness of two signed-int16 interpretations of a prefix.
    This is only a heuristic; it cannot establish sample type or calibration.
    """
    data = data[:8192]
    if len(data) < 4 or len(data) % 2:
        return 'inconclusive'
    scores = []
    for order in ('<', '>'):
        seq = [v[0] for v in struct.iter_unpack(order + 'h', data)]
        scores.append(sum(abs(a-b) for a,b in zip(seq, seq[1:])))
    if scores[0] == scores[1] or max(scores) < 4 * max(1, min(scores)):
        return 'inconclusive'
    return 'little_candidate' if scores[0] < scores[1] else 'big_candidate'


def fingerprint(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        prefix = stream.read(8192)
        h.update(prefix)
        size = len(prefix)
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
            size += len(chunk)
    return h.digest(), size, prefix


def inventory(paths, references=()):
    known = set()
    for path in references:
        p = Path(path)
        if p.suffix.lower() in EXTENSIONS and p.is_file() and not p.is_symlink():
            known.add((p.suffix.lower(), fingerprint(p)[0]))
    result = {}
    for path in paths:
        p = Path(path)
        ext = p.suffix.lower()
        if ext not in EXTENSIONS or not p.is_file() or p.is_symlink():
            continue
        digest, size, prefix = fingerprint(p)
        row = result.setdefault(ext, Counter())
        row['count'] += 1
        row['matches_reference'] += int((ext, digest) in known)
        row['jet_signature'] += int(prefix[4:19] == b'Standard Jet DB')
        row['even_size'] += int(size % 2 == 0)
        if ext == '.wfv':
            row[waveform_probe(prefix) if size % 2 == 0 else 'inconclusive'] += 1
    return {'format': 1, 'status': 'triage_only', 'by_extension': result}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--reference', type=Path)
    a = p.parse_args()
    if not a.directory.is_dir() or (a.reference and not a.reference.is_dir()):
        p.error('directory not available')
    print(json.dumps(inventory(a.directory.rglob('*'), a.reference.rglob('*') if a.reference else ()), indent=2))


if __name__ == '__main__':
    main()
