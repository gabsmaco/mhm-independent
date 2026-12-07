"""Experimental Jet3 mixed-row census; aggregate-only, no raw values or names.
Current schema only; rejects ambiguous trailers, flagged rows, and malformed offsets.
Format reference: MDB Tools HACKING.md, Jet3 Row Definition.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
from jet_measurement_lab import fields, row_counts, NUMERIC
from jet_schema_lab import PAGE, uint
from database_structure_lab import JET_SIGNATURE


def variable_bounds(row, maximum, slots, fixed_end):
    """Return (data end, variable boundaries), only unambiguous complete layouts."""
    if not 0 < maximum <= 255 or not 0 < slots <= maximum or not row or row[0] != maximum:
        raise ValueError('unsupported layout')
    if not 1 <= fixed_end <= PAGE or len(row) > PAGE:
        raise ValueError('invalid fixed extent')
    mask = (maximum+7)//8
    count_pos = len(row)-mask-1
    if count_pos < 2 or row[count_pos] != slots:
        raise ValueError('old or truncated layout')
    # One boundary per 256-byte segment plus possible padding jump (0xff).
    # Require EOD to exactly meet the trailer. Enumerate both boundary cases.
    candidates = []
    for jumps in range(max(0,(len(row)-1)//256-1), (len(row)-1)//256+1):
        start = count_pos-jumps-slots-1
        if start < fixed_end: continue
        jump = list(reversed(row[start+slots+1:count_pos]))
        if jump and jump[-1] == 255: jump.pop()
        if any(j > slots for j in jump) or any(a>b for a,b in zip(jump,jump[1:])):
            continue
        offsets = [low+256*sum(j<=i for j in jump)
                   for i,low in enumerate(reversed(row[start:start+slots+1]))]
        if offsets[-1]!=start or offsets[0]!=fixed_end or any(a>b for a,b in zip(offsets,offsets[1:])):
            continue
        candidates.append((start,tuple(offsets)))
    if len(candidates)!=1: raise ValueError('invalid or ambiguous offset trailer')
    return candidates[0]


def inspect_variable_fields(stream):
    stream.seek(0); header=stream.read(24)
    if len(header)!=24 or header[4:19]!=JET_SIGNATURE:return {'status':'unrecognized'}
    if uint(header,20)!=0:return {'status':'unsupported_version'}
    stats=Counter(); pages={}; stream.seek(0)
    while True:
        p=stream.read(PAGE)
        if len(p)!=PAGE:break
        i=stats['pages'];stats['pages']+=1
        if i and p[:2]==b'\x02\x01':pages[i]=p
    schemas={}
    for root in set(pages)-{uint(p,4) for p in pages.values()}:
        try:info,maximum,cols=fields(pages,root)
        except ValueError:continue
        slots=info['variable_slots'];fixed=[c for c in cols if c['fixed']]
        selected=[c for c in fixed if c['group'] and c['type'] in NUMERIC]
        if info['kind']!='user' or not slots or not selected:continue
        stats['mixed_candidate_tables']+=1
        if maximum!=len(cols) or not 0<maximum<=255 or sorted(c['number'] for c in cols)!=list(range(maximum)) or len(cols)-len(fixed)!=slots:
            stats['unsupported_schemas']+=1;continue
        end=max([1]+[1+c['offset']+c['size'] for c in fixed if c['type']!=1])
        if end>PAGE:stats['unsupported_schemas']+=1;continue
        schemas[root]=(maximum,slots,end,selected);stats['eligible_tables']+=1
    stream.seek(0)
    while True:
        p=stream.read(PAGE)
        if len(p)!=PAGE:break
        if p[:2]!=b'\x01\x01' or uint(p,4) not in schemas:continue
        maximum,slots,fixed_end,cols=schemas[uint(p,4)]
        n=uint(p,8,2);low=10+2*n
        if low>PAGE:stats['invalid_directories']+=1;continue
        entries=[uint(p,10+2*i,2) for i in range(n)]; offsets=[e&0x1fff for e in entries]
        if any(not low<=o<PAGE for o in offsets) or any(a<=b for a,b in zip(offsets,offsets[1:])):
            stats['invalid_directories']+=1;continue
        prev=PAGE
        for e,o in zip(entries,offsets):
            row=p[o:prev];prev=o
            if e&0xe000:stats['flagged_rows_skipped']+=1;continue
            try:end,bounds=variable_bounds(row,maximum,slots,fixed_end)
            except ValueError:stats['unsupported_rows']+=1;continue
            stats['mixed_rows_validated']+=1;stats['variable_slots_validated']+=len(bounds)-1
            stats['long_rows']+=len(row)>=256
            mask=(maximum+7)//8
            # Decode only fixed numeric fields, not text or variable values.
            stats.update(row_counts(row[:fixed_end]+row[-mask:],maximum,cols))
    return {'status':'experimental_candidates_only','counts':dict(stats)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('file',type=Path);a=p.parse_args()
    with a.file.open('rb') as f:print(json.dumps(inspect_variable_fields(f),indent=2))
