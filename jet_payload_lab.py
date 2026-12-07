"""Read-only Jet3 variable payload census; no strings, values or identifiers emitted.
Only complete current schema, unflagged rows and unambiguous trailers accepted.
Unit labels are exact ASCII allowlist matches, not verified measurement units.
"""
import argparse
import json
import math
import struct
from collections import Counter
from pathlib import Path
from database_structure_lab import JET_SIGNATURE
from jet_schema_lab import PAGE, uint, TYPES
from jet_measurement_lab import fields, NUMERIC
from jet_variable_lab import variable_bounds

UNIT_LABELS = {b'hz':'frequency', b'khz':'frequency', b'cpm':'frequency',
               b'rpm':'rotation', b'mm/s':'velocity', b'in/s':'velocity',
               b'm/s':'velocity', b'g':'acceleration', b'm/s2':'acceleration',
               b'm/s^2':'acceleration', b'mm':'displacement', b'um':'displacement',
               b'mil':'displacement', b'mils':'displacement', b'in':'displacement'}


def variable_schema(pages, root):
    info, maximum, cols = fields(pages, root)
    slots = info['variable_slots']
    if info['kind'] != 'user' or not slots:
        return None
    if not 0 < maximum <= 255 or maximum != len(cols) or sorted(c['number'] for c in cols) != list(range(maximum)):
        raise ValueError('unsupported column layout')
    parts, pos = [], root
    while pos:
        p = pages[pos]; parts.append(p if not parts else p[8:]); pos = uint(p,4)
    data = b''.join(parts)
    start = 43 + info['physical_indexes']*8
    var = []
    for i, col in enumerate(cols):
        if not col['fixed']:
            var.append((uint(data,start+18*i+3,2),col))
    if sorted(s for s,_ in var) != list(range(slots)):
        raise ValueError('unsupported variable slot map')
    end = max([1]+[1+c['offset']+c['size'] for c in cols if c['fixed'] and c['type']!=1])
    if end > PAGE: raise ValueError('fixed extent outside page')
    return maximum, slots, end, var


def payload_counts(row, schema):
    maximum, slots, fixed_end, var = schema
    _, bounds = variable_bounds(row,maximum,slots,fixed_end)
    mask = row[-((maximum+7)//8):]
    out = Counter()
    for slot, col in var:
        a,b = bounds[slot:slot+2]
        present = bool(mask[col['number']//8] & (1<<(col['number']%8)))
        if not present:
            if a!=b: raise ValueError('null variable has payload')
            out['null_slots']+=1; continue
        out['nonnull_slots']+=1
        kind = TYPES.get(col['type'],'unknown')
        out['nonnull_'+kind]+=1
        payload = row[a:b]
        if not payload: out['empty_slots']+=1
        if col['type'] in NUMERIC:
            fmt, width = NUMERIC[col['type']]
            if len(payload) != width or col['size'] != width:
                out['numeric_width_mismatch']+=1
            elif math.isfinite(struct.unpack('<'+fmt,payload)[0]):
                out['finite_variable_numeric']+=1
                if col['group']:
                    out['finite_variable_'+col['group']]+=1
            else:
                out['nonfinite_variable_numeric']+=1
        if kind in ('binary','ole','memo'):
            out['opaque_slots']+=1  # never dereference long-value pointers
        if col['group']=='units' and kind=='text':
            out['unit_candidates']+=1
            label = UNIT_LABELS.get(payload.strip().lower())
            out['unit_'+(label if label else 'unrecognized')]+=1
    return out


def inspect_payloads(stream):
    stream.seek(0); header=stream.read(24)
    if len(header)!=24 or header[4:19]!=JET_SIGNATURE: return {'status':'unrecognized'}
    if uint(header,20)!=0: return {'status':'unsupported_version'}
    stats=Counter(); pages={}; stream.seek(0)
    while True:
        p=stream.read(PAGE)
        if len(p)!=PAGE: break
        i=stats['pages']; stats['pages']+=1
        if i and p[:2]==b'\x02\x01': pages[i]=p
    schemas={}
    for root in set(pages)-{uint(p,4) for p in pages.values()}:
        try: schema=variable_schema(pages,root)
        except ValueError: stats['rejected_schemas']+=1;continue
        if schema is None: continue
        schemas[root]=schema; stats['eligible_tables']+=1
    stream.seek(0)
    while True:
        p=stream.read(PAGE)
        if len(p)!=PAGE:break
        if p[:2]!=b'\x01\x01' or uint(p,4) not in schemas:continue
        n=uint(p,8,2); low=10+2*n
        if low>PAGE:stats['invalid_directories']+=1;continue
        entries=[uint(p,10+2*i,2) for i in range(n)]; offsets=[e&0x1fff for e in entries]
        if any(not low<=o<PAGE for o in offsets) or any(a<=b for a,b in zip(offsets,offsets[1:])):
            stats['invalid_directories']+=1;continue
        prev=PAGE
        for e,o in zip(entries,offsets):
            row=p[o:prev];prev=o
            if e&0xe000:stats['flagged_rows_skipped']+=1;continue
            try: counts=payload_counts(row,schemas[uint(p,4)])
            except ValueError:stats['unsupported_rows']+=1;continue
            stats['rows_validated']+=1;stats.update(counts)
    return {'status':'experimental_candidates_only','counts':dict(stats)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('file',type=Path);a=p.parse_args()
    with a.file.open('rb') as f:print(json.dumps(inspect_payloads(f),indent=2))
