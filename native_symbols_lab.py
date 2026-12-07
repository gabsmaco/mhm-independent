"""Offline PE32 symbol table reader. Never loads or executes a binary.
Limited to ordinary imports and named exports; delay/bound imports not decoded.
"""
import struct
from pathlib import Path


def inspect(data):
    def read(fmt, off):
        if off < 0 or off + struct.calcsize(fmt) > len(data):
            raise ValueError('truncated PE')
        return struct.unpack_from(fmt, data, off)
    if data[:2] != b'MZ':
        raise ValueError('DOS signature')
    pe, = read('<I', 60)
    if data[pe:pe+4] != b'PE\0\0':
        raise ValueError('PE signature')
    machine, count, _, _, _, opt_size, _ = read('<HHIIIHH', pe+4)
    opt = pe+24
    if opt_size < 112 or read('<H', opt)[0] != 0x10b or machine != 0x14c:
        raise ValueError('x86 PE32 required')
    if opt + opt_size + count*40 > len(data) or not 1 <= count <= 96:
        raise ValueError('invalid section table')
    dirs, = read('<I', opt+92)
    if dirs < 2:
        raise ValueError('missing directories')
    sections = []
    for i in range(count):
        _, va, size, ptr = read('<IIII', opt+opt_size+40*i+8)
        if size and ptr+size > len(data):
            raise ValueError('invalid section bounds')
        sections.append((va, size, ptr))
    def mapped(rva, n=1):
        matches = [(ptr+rva-va, ptr+size) for va,size,ptr in sections if va <= rva and rva+n <= va+size]
        if len(matches) != 1:
            raise ValueError('unmapped or ambiguous RVA')
        return matches[0]
    def at(fmt, rva):
        return read(fmt, mapped(rva, struct.calcsize(fmt))[0])
    def string(rva):
        start,end = mapped(rva)
        stop = data.find(b'\0', start, min(end,start+4096))
        if stop < 0 or stop == start:
            raise ValueError('invalid symbol string')
        try:
            return data[start:stop].decode('ascii')
        except UnicodeDecodeError as exc:
            raise ValueError('non-ASCII symbol') from exc
    ex_rva,ex_size,im_rva,im_size = read('<IIII', opt+96)
    exports = {}
    if ex_rva:
        if ex_size < 40:
            raise ValueError('export directory size')
        base, nf, nn, fn, names, ords = at('<IIIIII', ex_rva+16)
        if nn > 100000 or nf > 100000:
            raise ValueError('export count limit')
        for i in range(nn):
            name = string(at('<I', names+4*i)[0]); j, = at('<H', ords+2*i)
            if j >= nf or name in exports:
                raise ValueError('invalid export ordinal/name')
            target, = at('<I', fn+4*j)
            if not target:
                raise ValueError('null named export')
            forward = string(target) if ex_rva <= target < ex_rva+ex_size else None
            exports[name] = {'ordinal':base+j,'forwarder':forward}
    imports = {}
    if im_rva:
        if im_size < 20 or im_size > 20*10000:
            raise ValueError('import directory size')
        for i in range(im_size//20):
            desc = at('<IIIII', im_rva+20*i)
            if not any(desc):
                break
            lookup,_,_,name,iat = desc
            dll = string(name).lower()
            if not (lookup or iat):
                raise ValueError('missing thunk table')
            symbols = imports.setdefault(dll, [])
            for j in range(100000):
                value, = at('<I', (lookup or iat)+4*j)
                if not value:
                    break
                symbols.append('#'+str(value&0xffff) if value&0x80000000 else string(value+2))
            else:
                raise ValueError('unterminated thunk table')
        else:
            raise ValueError('unterminated import directory')
    return {'machine':'x86','exports':exports,'imports':imports}


def inventory(path):
    return inspect(Path(path).read_bytes())


def links(catalogs):
    """Resolve only direct named imports against provided symbol catalogs."""
    normalized={k.lower():v for k,v in catalogs.items()}
    result=[]
    for source, info in sorted(normalized.items()):
        for target, symbols in sorted(info['imports'].items()):
            if target not in normalized:
                continue
            exports=normalized[target]['exports']
            result.append({'source':source,'target':target,
                           'matched': sorted(set(symbols)&exports.keys()),
                           'unresolved':sorted(set(symbols)-exports.keys())})
    return result
