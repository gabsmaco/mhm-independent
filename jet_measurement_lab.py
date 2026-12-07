"""Experimental Jet 3 field classification and fixed-only numeric row census.
Returns aggregate counts, never names, identifiers, paths or numeric values.
No database repair, password handling or import into production.
"""
import argparse
import json
import math
import re
import struct
from collections import Counter
from pathlib import Path
from jet_schema_lab import PAGE, definition, uint
from database_structure_lab import JET_SIGNATURE

# Exact names after punctuation normalization; meaning remains a hypothesis.
GROUPS = {
    'rotation': {'rpm','refrpm','speedrpm','rotationspeed','shaftspeed'},
    'frequency': {'frequency','freq','fmax','fmin','maxfrequency','minfrequency','samplefrequency','samplingfrequency','samplerate'},
    'amplitude': {'amplitude','rms','peak','peaktopeak','pkpk','overall','overallvalue','magnitude'},
    'vibration': {'acceleration','velocity','displacement','vibration','vibrationlevel'},
    'statistics': {'kurtosis','crestfactor','standarddeviation','skewness'},
    'limits': {'alarmlevel','alarmlimit','alertlimit','dangerlimit','upperlimit','lowerlimit','threshold'},
    'units': {'units','unitsdesc','unit','unitstype','engineeringunits','dynrangeunts'},
    'timestamp': {'timestamp','measurementdate','measurementtime','sampledate','sampletime','date','datetime'},
    'association': {'equipmentkeyid','componentkeyid','areakeyid','genericmpkeyid','shaftkeyid','databasekeyid','nodeid','pointid'},
}
NUMERIC = {2:('B',1),3:('h',2),4:('i',4),6:('f',4),7:('d',8)}


def classify(name):
    key = re.sub(r'[^a-z0-9]', '', name.lower())
    return next((group for group, names in GROUPS.items() if key in names), None)


def fields(pages, root):
    info = definition(pages, root)  # validates chain and header
    chunks, pos = [], root
    while pos:
        page = pages[pos]
        chunks.append(page if not chunks else page[8:])
        pos = uint(page,4)
    data = b''.join(chunks)
    limit = min(len(data), uint(data,8)+8)
    start = 43 + info['physical_indexes']*8
    pos = start + info['columns']*18
    cols = []
    for i in range(info['columns']):
        if pos >= limit: raise ValueError('missing name length')
        size = data[pos]; pos += 1
        if not size or pos+size > limit: raise ValueError('invalid name length')
        name = data[pos:pos+size].decode('cp1252', errors='replace'); pos += size
        if not name.isprintable(): raise ValueError('invalid name')
        desc = data[start+i*18:start+(i+1)*18]
        cols.append({'group':classify(name),'type':desc[0], 'number':uint(desc,1,2),
                     'fixed':bool(desc[13]&1), 'offset':uint(desc,14,2), 'size':uint(desc,16,2)})
    return info, uint(data,21,2), cols


def row_counts(row, maximum, cols):
    """Only current-layout rows in tables with zero variable slots are accepted."""
    if not row or not 0 < maximum <= 255 or row[0] != maximum:
        raise ValueError('unsupported row layout')
    masklen = (maximum+7)//8
    end = len(row)-masklen
    if end < 1: raise ValueError('truncated null mask')
    result = Counter()
    for col in cols:
        group = col['group']; typ = col['type']
        if group is None or typ not in NUMERIC or not col['fixed']: continue
        fmt, size = NUMERIC[typ]; n = col['number']; offset = 1+col['offset']
        if col['size'] != size or n >= maximum or offset+size > end:
            result['rejected_cells'] += 1; continue
        if not row[end+n//8] & (1<<(n%8)):
            result['null_cells'] += 1; continue
        value = struct.unpack_from('<'+fmt,row,offset)[0]
        if math.isfinite(value):
            result['finite_cells'] += 1
            result['finite_'+group] += 1
        else: result['nonfinite_cells'] += 1
    return result


def inspect_measurement_fields(stream):
    stream.seek(0); header=stream.read(24)
    if len(header)!=24 or header[4:19]!=JET_SIGNATURE: return {'status':'unrecognized'}
    if uint(header,20)!=0: return {'status':'unsupported_version'}
    pages={}; stats=Counter(); groups=Counter(); stream.seek(0)
    while True:
        page=stream.read(PAGE)
        if len(page)!=PAGE: break
        i=stats['pages']; stats['pages']+=1
        if i and page[:2]==b'\x02\x01': pages[i]=page
    roots=set(pages)-{uint(p,4) for p in pages.values()}
    schemas={}
    for root in roots:
        try: info, maximum, cols=fields(pages,root)
        except ValueError: stats['rejected_definitions']+=1; continue
        if info['kind']!='user': continue
        stats['user_definitions']+=1; stats['names_parsed']+=len(cols)
        selected=[c for c in cols if c['group']]
        if not selected: continue
        stats['candidate_tables']+=1; stats['candidate_fields']+=len(selected)
        groups.update(c['group'] for c in selected)
        fixed_numeric=[c for c in selected if c['fixed'] and c['type'] in NUMERIC]
        stats['fixed_numeric_candidates']+=len(fixed_numeric)
        if info['variable_slots']==0 and maximum==len(cols) and all(c['fixed'] for c in cols) and fixed_numeric:
            schemas[root]=(maximum,fixed_numeric); stats['fixed_only_tables']+=1
    stream.seek(0)
    while True:
        page=stream.read(PAGE)
        if len(page)!=PAGE: break
        if page[:2]!=b'\x01\x01' or uint(page,4) not in schemas: continue
        maximum,cols=schemas[uint(page,4)]; n=uint(page,8,2); low=10+2*n
        if low>PAGE: stats['invalid_directories']+=1; continue
        entries=[uint(page,10+2*i,2) for i in range(n)]
        offsets=[e&0x1fff for e in entries]
        if any(not low<=o<PAGE for o in offsets) or any(a<=b for a,b in zip(offsets,offsets[1:])):
            stats['invalid_directories']+=1; continue
        previous=PAGE
        for e,o in zip(entries,offsets):
            row=page[o:previous]; previous=o
            if e&0xe000: stats['flagged_rows_skipped']+=1; continue
            try: counts=row_counts(row,maximum,cols)
            except ValueError: stats['unsupported_rows']+=1; continue
            stats['rows_examined']+=1; stats.update(counts)
    return {'status':'experimental_candidates_only','counts':dict(stats),'field_groups':dict(groups)}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('file',type=Path); a=p.parse_args()
    with a.file.open('rb') as f: print(json.dumps(inspect_measurement_fields(f),indent=2))

if __name__=='__main__': main()
