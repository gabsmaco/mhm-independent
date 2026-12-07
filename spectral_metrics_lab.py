"""Independent window metrics and integrated PSD; no original equivalence claim."""
import math
import numpy as np
from spectrum_lab import window


def window_metrics(n, fs, kind='hann'):
    if not math.isfinite(fs) or fs <= 0:
        raise ValueError('invalid sample rate')
    w = window(n, kind)
    gain = float(np.mean(w))
    enbw = float(n*np.dot(w,w)/w.sum()**2)
    return {'coherent_gain': gain, 'enbw_bins': enbw, 'enbw_hz': enbw*(fs/n)}


def band_rms(psd, fs, n, low, high):
    """Integrate one-sided PSD by bin centers, inclusive endpoints, no interpolation."""
    if not isinstance(n, int) or n < 4 or not all(map(math.isfinite,(fs,low,high))) or not 0 <= low <= high <= fs/2 or fs <= 0:
        raise ValueError('invalid band geometry')
    p = np.asarray(psd, dtype=float)
    if p.shape != (n//2+1,) or not np.isfinite(p).all() or np.any(p<0):
        raise ValueError('invalid PSD')
    f = np.arange(p.size)*(fs/n)
    selected = p[(f>=low)&(f<=high)]
    with np.errstate(over='raise', invalid='raise'):
        return math.sqrt(float(np.sum(selected*(fs/n))))
