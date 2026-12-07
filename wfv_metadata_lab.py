"""Local structural cross-check of WFV/TTT/RBM; no physical interpretation."""
import argparse
import json
import mmap
import re
import struct
from pathlib import Path
from legacy_waveform_lab import read_bounded, ttt_profile


def inspect_metadata(wfv, rbm, ttt=None):
    """Report only structural observations; filenames/contents not exported."""
    w, r = Path(wfv), Path(rbm)
    if not re.fullmatch(r'[ -~]{8}\.wfv', w.name, re.I) or any(c in w.name for c in '/\\:'):
        raise ValueError('Nome WFV fora do padrão experimental')
    if r.suffix.lower() != '.rbm' or r.is_symlink() or not r.is_file():
        raise ValueError('RBM regular obrigatório')
    raw = read_bounded(w)
    if len(raw) < 4 or len(raw) % 2:
        raise ValueError('Comprimento WFV inválido')
    n = len(raw)//2
    aux = None
    if ttt is not None:
        t = Path(ttt)
        if t.suffix.lower() != '.ttt' or t.stem.lower() != w.stem.lower():
            raise ValueError('TTT deve ter mesma base de nome')
        aux = ttt_profile(read_bounded(t), n)
    result = dict(status='unconfirmed', word_count=n, ttt_layout_consistent=None if aux is None else aux['layout_consistent'],
                  reference='absent', repeated_field_52_116=None, field172_nonzero=None, field180_nonzero=None,
                  sample_rate_hz=None, physical_scale=None, physical_unit=None, channel_layout=None,
                  eligible_for_measurement_import=False)
    with r.open('rb') as f:
        if not r.stat().st_size:
            return result
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
            pattern = re.compile(re.escape(w.name.encode('ascii')), re.I)
            first = pattern.search(m)
            if first is None:
                return result
            if pattern.search(m, first.end()) is not None:
                result['reference'] = 'ambiguous'
                return result
            start = first.start()-156
            if start < 0 or start % 512 or start+512 > len(m) or m[first.end():first.end()+3] != b'\0'*3:
                result['reference'] = 'unexpected_layout'
                return result
            b = m[start:start+512]
    result.update(reference='candidate', repeated_field_52_116=b[52:56]==b[116:120],
                  field172_nonzero=struct.unpack_from('<I',b,172)[0]!=0,
                  field180_nonzero=struct.unpack_from('<I',b,180)[0]!=0)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('wfv'); p.add_argument('rbm'); p.add_argument('--ttt')
    a=p.parse_args(); print(json.dumps(inspect_metadata(a.wfv,a.rbm,a.ttt), indent=2, allow_nan=False))

if __name__=='__main__': main()
