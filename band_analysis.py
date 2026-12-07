"""Offline band energy tools. Engineering and IL observations are separate."""
import math
import numpy as np
from spectrum_lab import spectrum


def band_energy(data, fs, low, high, kind='hann', remove_dc=True):
    """Integrate one-sided PSD bins with centers in [low, high].

    Returns RMS, energy, peak bin and bin count. No partial-bin interpolation.
    """
    if not all(math.isfinite(v) for v in (fs, low, high)) or not 0 <= low <= high <= fs/2 or fs <= 0:
        raise ValueError('Invalid frequency band')
    f, a, p = spectrum(data, fs, kind, remove_dc)
    ids = np.flatnonzero((f >= low) & (f <= high))
    if not len(ids):
        return {'rms': 0., 'energy': 0., 'peak_hz': None, 'peak_amplitude': None, 'bins': 0}
    energy = math.fsum(float(p[i])*(fs/len(data)) for i in ids)
    if not math.isfinite(energy):
        raise ValueError('Unrepresentable energy')
    k = ids[np.argmax(a[ids])]
    return {'rms': math.sqrt(energy), 'energy': energy, 'peak_hz': float(f[k]),
            'peak_amplitude': float(a[k]), 'bins': int(len(ids))}


def observed_band_rss(magnitudes, first, last, selector=0):
    """IL-informed isolated candidate, with explicit inclusive zero-based bins.

    Assumes caller supplies already-converted magnitudes. No frequency mapping,
    unit conversion, or selector semantics beyond the observed numeric value.
    """
    a = np.asarray(magnitudes, dtype=np.float64)
    if a.ndim != 1 or not np.isfinite(a).all() or (a < 0).any():
        raise ValueError('Invalid magnitudes')
    if type(first) is not int or type(last) is not int or not 0 <= first <= last < len(a):
        raise ValueError('Invalid inclusive bin range')
    if type(selector) is not int or selector not in (0, 1):
        raise ValueError('Only experimental selectors 0 and 1 are supported')
    # Float32 input and intermediate output reflect the observed interface.
    with np.errstate(over='raise', invalid='raise'):
        a = a[first:last+1].astype(np.float32)
        rss = np.float32(math.sqrt(math.fsum(float(v)**2 for v in a)))
        if selector == 1:
            rss = np.float32(rss * np.float32(0.8164966702461243))
    if not math.isfinite(float(rss)):
        raise ValueError('Unrepresentable RSS')
    return float(rss)
