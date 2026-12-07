"""Read-only inventory of authorized exports; does not decode proprietary data."""
import argparse, csv, hashlib, json, io
from pathlib import Path

def inspect_file(path):
    p=Path(path); h=hashlib.sha256(); size=0
    with p.open('rb') as f:
        prefix=f.read(65536); h.update(prefix); size=len(prefix)
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block); size+=len(block)
    kind='unknown'; header=None
    if prefix.startswith(b'SQLite format 3\x00'): kind='sqlite_signature'
    elif prefix.startswith(b'PK\x03\x04'): kind='zip_signature'
    elif prefix.startswith(b'7z\xbc\xaf\x27\x1c'): kind='7z_signature'
    else:
        try:
            s=prefix.decode('utf-8-sig'); lines=s.splitlines()
            if lines and '\x00' not in s:
                kind='utf8_text'
                if lines[0]=='value': kind='neutral_csv_candidate'; header=['value']
                elif len(lines)>1:
                    try:
                        d=csv.Sniffer().sniff('\n'.join(lines[:10]),delimiters=',;\t'); header=next(csv.reader([lines[0]],d)); kind='delimited_text_candidate'
                    except csv.Error: pass
        except UnicodeDecodeError: pass
    return dict(name=p.name,size_bytes=size,sha256=h.hexdigest(),kind=kind,header=header)

def inventory(folder):
    root=Path(folder)
    if not root.is_dir(): raise ValueError('Diretorio inexistente')
    return [dict(inspect_file(p),relative_path=p.relative_to(root).as_posix()) for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink() and not any(x.is_symlink() for x in p.parents if x!=root)]

def main():
    a=argparse.ArgumentParser(); a.add_argument('folder'); a.add_argument('--output',required=True); args=a.parse_args()
    root=Path(args.folder).resolve(); out=Path(args.output).resolve()
    if out.is_relative_to(root): a.error('Salve o inventario fora da pasta de origem')
    data=inventory(root)
    with out.open('x',encoding='utf-8') as f: json.dump({'schema':1,'files':data,'note':'Assinaturas e candidatos, nao formatos CSI confirmados'},f,ensure_ascii=False,indent=2)
if __name__=='__main__': main()
