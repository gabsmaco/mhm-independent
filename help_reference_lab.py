"""Local, read-only help-map audit. Returns aggregate counts, never raw identifiers."""
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET
from chm_catalog_lab import inventory


def audit(data, catalogs):
    if len(data) > 8*1024*1024 or b'\x00' in data or b'<!' in data:
        raise ValueError('unsupported XML')
    root = ET.fromstring(data)
    if root.tag != 'help':
        raise ValueError('help root required')
    normalized = {}
    for name, pages in catalogs.items():
        key = name.casefold()
        if key in normalized:
            raise ValueError('ambiguous manual')
        normalized[key] = {p.lstrip('/').casefold() for p in pages}
    counts = Counter()
    for form in root.iter('form'):
        counts['forms'] += 1
        manual = form.find('chmfile')
        name = (manual.get('name') or '').casefold() if manual is not None else ''
        counts['controls'] += sum(1 for _ in form.iter('control'))
        for anchor in form.iter('anchor'):
            target = (anchor.get('name') or '').strip()
            if not target:
                counts['empty'] += 1
                continue
            page, _, fragment = target.partition('#')
            counts['nonempty'] += 1
            if name not in normalized:
                counts['manual_missing'] += 1
            elif page.lstrip('/').casefold() not in normalized[name]:
                counts['page_missing'] += 1
            else:
                counts['page_matched'] += 1
                counts['fragment_unverified'] += bool(fragment)
    return dict(counts)


def audit_files(xml_path, manual_directory):
    catalogs = {p.name: [e.name for e in inventory(p)] for p in Path(manual_directory).glob('*.chm')}
    return audit(Path(xml_path).read_bytes(), catalogs)


def report_container(data):
    """Recognize the CFB header only; never claim to parse Crystal Reports."""
    if len(data) < 512 or data[:8] != bytes.fromhex('d0cf11e0a1b11ae1'):
        return 'unknown'
    if data[28:30] != b'\xfe\xff':
        return 'unsupported_byte_order'
    major = int.from_bytes(data[26:28], 'little')
    shift = int.from_bytes(data[30:32], 'little')
    if (major, shift) not in ((3,9),(4,12)) or len(data) < (1 << shift) or len(data) % (1 << shift):
        return 'invalid_geometry'
    return 'cfb_header_candidate'

if __name__ == '__main__':
    import argparse, json
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('xml'); p.add_argument('manual_directory')
    args = p.parse_args()
    print(json.dumps(audit_files(args.xml, args.manual_directory), indent=2))
