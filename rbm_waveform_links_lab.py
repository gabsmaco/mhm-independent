"""Read-only literal filename reference census; no record semantics inferred."""
import mmap
import re
from pathlib import Path


def census(rbm, names):
    p = Path(rbm)
    if p.is_symlink() or not p.is_file():
        raise ValueError('Regular file required')
    names = list(names)
    if len(names) > 10000 or any(not isinstance(n, str) or not re.fullmatch(r'[ -~]{1,64}\.WFV', n, re.I) or any(c in n for c in '/\\:') for n in names):
        raise ValueError('Invalid candidate filenames')
    names = sorted(set(n.lower() for n in names))
    result = {'unique_names': len(names), 'absent': 0, 'single': 0, 'multiple': 0, 'crosses_512_boundary': 0}
    with p.open('rb') as f:
        if p.stat().st_size == 0:
            result['absent'] = len(names)
            return result
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            for name in names:
                pattern = re.compile(re.escape(name.encode('ascii')), re.I)
                count = 0
                for match in pattern.finditer(data):
                    count += 1
                    if match.start()//512 != (match.end()-1)//512:
                        result['crosses_512_boundary'] += 1
                result['absent' if count == 0 else 'single' if count == 1 else 'multiple'] += 1
    return result
