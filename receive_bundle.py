"""Verify capture packages without extracting or interpreting proprietary files."""
import argparse, hashlib, json, re, stat, zipfile
from pathlib import Path
import alert_log
from transfer_paths import validate_paths

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError('Chave JSON duplicada')
        result[k]=v
    return result

def reject_constant(value):
    raise ValueError("Constante JSON inválida: " + value)

def _verify(path, max_bytes=2*1024**3, max_files=10000):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist(); names=[i.filename for i in infos]
        if len(infos)>max_files+1 or len(set(names))!=len(names): raise ValueError('Quantidade ou nomes duplicados')
        validate_paths(names)
        name_set=set(names)
        if 'manifest.json' not in names: raise ValueError('Manifesto ausente')
        if sum(i.file_size for i in infos)>max_bytes or z.getinfo('manifest.json').file_size>4*1024**2: raise ValueError('Limite de tamanho excedido')
        for i in infos:
            if i.is_dir() or stat.S_IFMT(i.external_attr>>16) not in (0, stat.S_IFREG) or i.flag_bits&1: raise ValueError('Entrada não suportada')
        m=json.loads(z.read('manifest.json'),object_pairs_hook=unique,parse_constant=reject_constant)
        if not isinstance(m,dict) or type(m.get('schema')) is not int or m.get('schema')!=1: raise ValueError('Schema inválido')
        meta=m.get('metadata'); entries=m.get('files')
        if not isinstance(meta,dict) or meta.get('origin') not in ('synthetic','authorized_export'): raise ValueError('Origem inválida')
        if any(not isinstance(meta.get(k),str) or not meta[k].strip() for k in ('device_model','software_version','export_operation')): raise ValueError('Metadados incompletos')
        if not isinstance(entries,list) or not entries: raise ValueError('Lista vazia ou inválida')
        seen=set(); results=[]
        for e in entries:
            if not isinstance(e,dict): raise ValueError('Entrada inválida')
            n=e.get('path'); size=e.get('size_bytes'); digest=e.get('sha256')
            if not isinstance(n,str) or not n.startswith('exports/') or any(p in ('','.','..') or ':' in p or '\\' in p for p in n.split('/')) or n in seen: raise ValueError('Caminho inválido')
            if type(size) is not int or size<0 or not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest): raise ValueError('Metadados de arquivo inválidos')
            if n not in name_set or z.getinfo(n).file_size!=size: raise ValueError('Arquivo ausente ou tamanho divergente')
            seen.add(n); h=hashlib.sha256(); count=0; prefix=b''
            with z.open(n) as f:
                for block in iter(lambda:f.read(1024*1024),b''):
                    count+=len(block)
                    if count>size: raise ValueError('Tamanho excedido')
                    h.update(block); prefix=(prefix+block)[:32]
            if count!=size or h.hexdigest()!=digest: raise ValueError('Integridade divergente')
            kind=next((k for sig,k in [(b'SQLite format 3\x00','sqlite_signature'),(b'PK\x03\x04','zip_signature'),(b'7z\xbc\xaf\x27\x1c','7z_signature')] if prefix.startswith(sig)),'unknown')
            results.append(dict(path=n,size_bytes=size,sha256=digest,kind=kind))
        if seen|{'manifest.json'}!=name_set: raise ValueError('Arquivos não declarados')
        return dict(schema=1,metadata=meta,files=results,note='Integridade interna verificada; origem declarada, formato CSI não confirmado')

def verify(path, max_bytes=2*1024**3, max_files=10000):
    """_verify + ALERT.LOG event on rejection (never the member names or hashes; logging never changes the outcome)."""
    try: return _verify(path, max_bytes, max_files)
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        try: alert_log.event('MHM-2002', 'pacote recusado: ' + alert_log.sanitize_exception(exc), component='receive_bundle', exc=type(exc).__name__)
        except Exception: pass
        raise

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('bundle'); p.add_argument('output'); a=p.parse_args()
    result=verify(a.bundle)
    with Path(a.output).open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,indent=2)
if __name__=='__main__': main()
