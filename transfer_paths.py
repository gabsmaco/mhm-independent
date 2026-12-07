"""Portable neutral capture paths; no proprietary protocol assumptions."""
import re
import unicodedata

_RESERVED = re.compile(r'^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])$', re.I)

def portable_key(name):
    parts = name.split('/')
    for p in parts:
        if (not p or p in ('.', '..') or p.endswith((' ', '.')) or
            any(ord(c)<32 or c in '<>:"\\|?*' for c in p) or
            _RESERVED.fullmatch(p.split('.')[0].rstrip(' '))):
            raise ValueError('Caminho incompatível com Windows')
    return unicodedata.normalize('NFC', name).casefold()

def validate_paths(names):
    keys=set()
    for name in names:
        key=portable_key(name)
        if key in keys: raise ValueError('Colisão de nomes portáveis')
        keys.add(key)
    for key in keys:
        parts=key.split('/')
        if any('/'.join(parts[:i]) in keys for i in range(1,len(parts))):
            raise ValueError('Colisão entre arquivo e diretório')
