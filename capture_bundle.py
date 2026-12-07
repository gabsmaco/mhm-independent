"""Package authorized exports without decoding or changing originals."""
import argparse, hashlib, json, stat, zipfile
from pathlib import Path
from transfer_paths import validate_paths

def capture(source, metadata, output, *, max_bytes=2*1024**3, max_files=10000):
    root=Path(source).resolve(); out=Path(output).resolve()
    if not root.is_dir() or out.is_relative_to(root):
        raise ValueError('Pasta inválida ou saída dentro da origem')
    if not isinstance(metadata,dict) or metadata.get('origin') not in ('synthetic','authorized_export'):
        raise ValueError('Declare origin: synthetic ou authorized_export')
    for key in ('device_model','software_version','export_operation'):
        if not isinstance(metadata.get(key),str) or not metadata[key].strip():
            raise ValueError(f'Metadado obrigatório: {key}; use desconhecido se necessário')
    files=[]
    for p in sorted(root.rglob('*')):
        if p.is_symlink(): raise ValueError('Links não permitidos')
        if p.is_dir(): continue
        if not stat.S_ISREG(p.stat().st_mode): raise ValueError('Arquivo não regular')
        files.append(p)
        if len(files)>max_files: raise ValueError("Limite de arquivos excedido")
    if not files: raise ValueError('Pasta vazia')
    validate_paths(["exports/"+p.relative_to(root).as_posix() for p in files])
    if sum(p.stat().st_size for p in files)>max_bytes: raise ValueError("Limite de tamanho excedido")
    total=0
    created=False
    try:
        with out.open('xb') as raw:
            created=True
            with zipfile.ZipFile(raw,'w',zipfile.ZIP_DEFLATED) as z:
                entries=[]
                for p in files:
                    name='exports/'+p.relative_to(root).as_posix(); h=hashlib.sha256(); n=0
                    with p.open('rb') as f, z.open(name,'w',force_zip64=True) as dest:
                        before=p.stat()
                        for block in iter(lambda:f.read(1024*1024),b''):
                            n+=len(block); total+=len(block)
                            if total>max_bytes: raise ValueError("Limite de tamanho excedido")
                            h.update(block); dest.write(block)
                        after=p.stat()
                    if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns) or n!=before.st_size:
                        raise ValueError('Arquivo alterado durante captura')
                    entries.append(dict(path=name,size_bytes=n,sha256=h.hexdigest()))
                manifest=dict(schema=1,metadata=metadata,files=entries,note='Formato CSI não identificado; origem declarada pelo operador')
                encoded=json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')
                if len(encoded)>4*1024**2 or total+len(encoded)>max_bytes: raise ValueError('Limite de manifesto ou tamanho excedido')
                z.writestr('manifest.json',encoded)
        return manifest
    except BaseException:
        if created: out.unlink(missing_ok=True)
        raise

def main():
    a=argparse.ArgumentParser(description=__doc__); a.add_argument('source'); a.add_argument('metadata'); a.add_argument('output'); args=a.parse_args()
    capture(args.source,json.loads(Path(args.metadata).read_text(encoding='utf-8-sig')),args.output)
if __name__=='__main__': main()
