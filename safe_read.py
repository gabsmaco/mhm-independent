"""Bounded whole-file reads for direct imports (CLI, batch, GUI)."""
from pathlib import Path

MAX_INPUT_BYTES = 16 * 1024 * 1024  # same limit as bundle_import.LIMIT

def read_limited(path, limit=MAX_INPUT_BYTES):
    """Return the file bytes, refusing anything above limit (checked before and while reading)."""
    p = Path(path)
    if p.stat().st_size > limit: raise ValueError(f'Arquivo acima do limite de {limit} bytes')
    with open(p, 'rb') as f: raw = f.read(limit + 1)
    if len(raw) > limit: raise ValueError(f'Arquivo acima do limite de {limit} bytes')
    return raw
