"""Read-only CHM v3 directory inventory. Does not decompress LZX or render HTML."""
from dataclasses import dataclass
from pathlib import Path
import struct

@dataclass(frozen=True)
class Entry:
    name: str
    section: int
    offset: int
    length: int

def encint(data, pos, end):
    value = 0
    for _ in range(9):
        if pos >= end:
            raise ValueError('ENCINT truncated')
        b = data[pos]; pos += 1
        value = (value << 7) | (b & 127)
        if not b & 128:
            return value, pos
    raise ValueError('ENCINT too long')

def catalog(data):
    def u32(off): return struct.unpack_from('<I', data, off)[0]
    def u64(off): return struct.unpack_from('<Q', data, off)[0]
    if len(data) < 96 or data[:4] != b'ITSF' or u32(4) != 3 or u32(8) < 96:
        raise ValueError('CHM v3 required')
    start, length, content = u64(72), u64(80), u64(88)
    if length < 84 or start < u32(8) or start + length > len(data) or content < start + length or content > len(data):
        raise ValueError('invalid section bounds')
    if data[start:start+4] != b'ITSP' or u32(start+4) != 1:
        raise ValueError('invalid directory header')
    header, size = u32(start+8), u32(start+16)
    first, last, count = u32(start+32), u32(start+36), u32(start+44)
    if header < 84 or size < 24 or header + count * size > length or not first <= last < count:
        raise ValueError('invalid directory geometry')
    result = []
    for i in range(first, last+1):
        p = start + header + i*size
        if data[p:p+4] != b'PMGL':
            raise ValueError('unexpected listing chunk')
        free = u32(p+4)
        if not 2 <= free <= size-20:
            raise ValueError('invalid quickref bounds')
        end = p+size-free
        pos = p+20
        seen = 0
        while pos < end:
            n, pos = encint(data, pos, end)
            if not n or pos+n > end:
                raise ValueError('invalid entry name')
            name = data[pos:pos+n].decode('utf-8', errors='strict'); pos += n
            section, pos = encint(data, pos, end)
            offset, pos = encint(data, pos, end)
            length_, pos = encint(data, pos, end)
            if section == 0 and content+offset+length_ > len(data):
                raise ValueError('uncompressed entry outside file')
            result.append(Entry(name, section, offset, length_)); seen += 1
        if seen != struct.unpack_from('<H', data, p+size-2)[0]:
            raise ValueError('entry count mismatch')
    return result

def inventory(path):
    return catalog(Path(path).read_bytes())
