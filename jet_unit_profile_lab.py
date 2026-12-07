"""Aggregate-only profiling of Jet3 unit fields; never emits raw unit text or IDs."""
import re
from collections import Counter
from jet_payload_lab import variable_schema, UNIT_LABELS
from jet_variable_lab import variable_bounds
from database_structure_lab import JET_SIGNATURE
from jet_schema_lab import PAGE,uint


def unit_shape(payload):
    text=payload.strip(b' \t\r\n\x00')
    if not text:return 'empty'
    if text.lower() in UNIT_LABELS:return 'known_label'
    if re.fullmatch(rb'[+-]?\d+',text):return 'integer_text'
    if re.fullmatch(rb'[+-]?\d+[.,]\d+',text):return 'decimal_text'
    if any(b<32 or b>126 for b in text):return 'non_ascii_or_control'
    return 'other_printable'


def inspect_unit_shapes(stream):
    stream.seek(0);header=stream.read(24)
    if len(header)!=24 or header[4:19]!=JET_SIGNATURE or uint(header,20)!=0:
        return {'status':'unsupported'}
    pages={}; stats=Counter();stream.seek(0)
    while True:
        p=stream.read(PAGE)
        if len(p)!=PAGE:break
        n=stats['pages'];stats['pages']+=1
        if n and p[:2]==b'\x02\x01':pages[n]=p
    schemas={}
    for root in set(pages)-{uint(p,4) for p in pages.values()}:
        try:s=variable_schema(pages,root)
        except ValueError:continue
        if s is not None and any(c['group']=='units' and c['type']==10 for _,c in s[3]):schemas[root]=s
    stats['eligible_tables']=len(schemas);stream.seek(0)
    while True:
        p=stream.read(PAGE)
        if len(p)!=PAGE:break
        if p[:2]!=b'\x01\x01' or uint(p,4) not in schemas:continue
        maximum,slots,end,var=schemas[uint(p,4)]
        n=uint(p,8,2);low=10+2*n
        if low>PAGE:continue
        entries=[uint(p,10+2*i,2) for i in range(n)];offsets=[e&0x1fff for e in entries]
        if any(not low<=o<PAGE for o in offsets) or any(a<=b for a,b in zip(offsets,offsets[1:])):continue
        prev=PAGE
        for e,o in zip(entries,offsets):
            row=p[o:prev];prev=o
            if e&0xe000:continue
            try:_,bounds=variable_bounds(row,maximum,slots,end)
            except ValueError:continue
            mask=row[-((maximum+7)//8):]
            # Reject malformed null payloads consistently with prior reader.
            if any(not (mask[c['number']//8] & (1<<(c['number']%8))) and bounds[i]!=bounds[i+1] for i,c in var):continue
            for i,c in var:
                if c['group']!='units' or c['type']!=10:continue
                if not mask[c['number']//8] & (1<<(c['number']%8)):continue
                stats['unit_candidates']+=1
                stats[unit_shape(row[bounds[i]:bounds[i+1]])]+=1
    return {'status':'experimental_candidates_only','counts':dict(stats)}
