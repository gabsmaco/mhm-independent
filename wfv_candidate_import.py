"""Independent read-only WFV candidate export; never a calibrated measurement."""
import argparse
import csv
import hashlib
import io
import json
import mmap
import re
import struct
import zipfile
from pathlib import Path
from legacy_waveform_lab import counts, read_bounded, ttt_profile


def block_profile(rbm, names_with_ttt):
    """Aggregate structural observations, not decoded field semantics.

    Names map to whether a same-stem TTT exists. Only unique matches at the
    observed offset in a complete 512-byte block enter field comparisons.
    """
    pairs = {}
    for name, present in names_with_ttt.items():
        if (not isinstance(name, str) or not re.fullmatch(r'[ -~]{1,64}\.WFV', name, re.I)
                or any(c in name for c in '/\\:') or type(present) is not bool):
            raise ValueError('Invalid candidate reference')
        if name.lower() in pairs and pairs[name.lower()] != present:
            raise ValueError('Conflicting duplicate reference')
        pairs[name.lower()] = present
    if len(pairs) > 10000:
        raise ValueError('Too many references')
    p = Path(rbm)
    if p.is_symlink() or not p.is_file():
        raise ValueError('Regular RBM required')
    result = dict(references=len(pairs), absent=0, multiple=0, other_layout=0,
                  matching_layout=0, word128_one_or_two=0, word152_one=0,
                  ttt_present=0, ttt_absent=0, word172_nonzero_with_ttt=0,
                  word172_zero_without_ttt=0, word180_nonzero_with_ttt=0,
                  word180_zero_without_ttt=0, flag171_one_without_ttt=0)
    with p.open('rb') as stream:
        if not p.stat().st_size:
            result['absent'] = len(pairs)
            return result
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
            for name, present in pairs.items():
                pattern = re.compile(re.escape(name.encode('ascii')), re.I)
                first = pattern.search(data)
                if first is None:
                    result['absent'] += 1
                    continue
                if pattern.search(data, first.end()) is not None:
                    result['multiple'] += 1
                    continue
                start = first.start() - 156
                if (start < 0 or start % 512 or start + 512 > len(data)
                        or len(name) != 12 or data[first.end():first.end()+3] != b'\0'*3):
                    result['other_layout'] += 1
                    continue
                b = data[start:start+512]
                word = lambda off: struct.unpack_from('<I', b, off)[0]
                result['matching_layout'] += 1
                result['word128_one_or_two'] += word(128) in (1, 2)
                result['word152_one'] += word(152) == 1
                if present:
                    result['ttt_present'] += 1
                    result['word172_nonzero_with_ttt'] += word(172) != 0
                    result['word180_nonzero_with_ttt'] += word(180) != 0
                else:
                    result['ttt_absent'] += 1
                    result['word172_zero_without_ttt'] += word(172) == 0
                    result['word180_zero_without_ttt'] += word(180) == 0
                    result['flag171_one_without_ttt'] += b[171] == 1
    return result


def export_candidate(wfv, output, endian, ttt=None):
    """Explicit byte-order hypothesis; isolated ZIP, no SQLite or physical units."""
    p, out = Path(wfv), Path(output)
    if p.suffix.lower() != '.wfv' or out.suffix.lower() != '.zip':
        raise ValueError('Expected WFV input and ZIP output')
    raw = read_bounded(p)
    words = counts(raw, endian)
    metadata = {'format': 'wfv-candidate-1', 'status': 'uncalibrated_candidate',
                'layout': 'whole_file_signed_int16', 'byte_order_hypothesis': endian,
                'word_count': len(words), 'sha256_source': hashlib.sha256(raw).hexdigest(),
                'sample_rate_hz': None, 'physical_unit': None, 'physical_scale': None,
                'channel_layout': None, 'eligible_for_measurement_import': False}
    if ttt is not None:
        t = Path(ttt)
        if t.suffix.lower() != '.ttt' or t.stem.lower() != p.stem.lower():
            raise ValueError('TTT must have matching stem')
        aux = read_bounded(t)
        metadata['ttt'] = ttt_profile(aux, len(words))
        metadata['sha256_ttt'] = hashlib.sha256(aux).hexdigest()
    # Exclusive creation prevents replacing an existing result or source.
    with out.open('xb') as stream:
        try:
            with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr('candidate.json', json.dumps(metadata, indent=2, allow_nan=False))
                with z.open('raw_words.csv', 'w') as entry:
                    with io.TextIOWrapper(entry, encoding='utf-8', newline='') as text:
                        writer = csv.writer(text)
                        writer.writerow(['word_index', 'raw_int16'])
                        writer.writerows((i, int(v)) for i, v in enumerate(words))
        except BaseException:
            stream.close()
            out.unlink()
            raise
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wfv'); parser.add_argument('output')
    parser.add_argument('--endian', required=True, choices=['little', 'big'])
    parser.add_argument('--ttt')
    args = parser.parse_args()
    print(json.dumps(export_candidate(args.wfv, args.output, args.endian, args.ttt), indent=2))


if __name__ == '__main__':
    main()
