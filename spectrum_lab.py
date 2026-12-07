"""Independent offline spectral analysis; no claim of binary equivalence."""
import math
import numpy as np


def _signal(data, fs):
    x = np.asarray(data, dtype=np.float64)
    if x.ndim != 1 or x.size < 4 or not np.isfinite(x).all():
        raise ValueError('finite 1-D signal with at least 4 samples required')
    if not math.isfinite(fs) or fs <= 0:
        raise ValueError('invalid sample rate')
    return x


WINDOW_NAMES = {'rectangular': 'retangular', 'hann': 'hann', 'hamming': 'hamming', 'flattop': 'flattop'}
SCALLOPING_NOTE = ('Amplitude lida no bin mais alto, sem interpolacao: entre dois bins (scalloping) a janela retangular '
                   'subestima ate cerca de 36 %, hann ate cerca de 15 %, flattop cerca de 0,1 % (medido com seno sintetico a meio bin, N=1024). O valor depende da janela.')

def amplitude_label(kind, unit):
    """Text that must accompany any displayed spectral amplitude: window, estimator, convention, unit."""
    if kind not in WINDOW_NAMES: raise ValueError('unknown window')
    return f'FFT janela {WINDOW_NAMES[kind]} | amplitude de pico (0-pico), maximo do bin | {unit}'

def window(n, kind='hann'):
    if not isinstance(n, int) or n < 4:
        raise ValueError('at least four samples required')
    if kind == 'rectangular':
        return np.ones(n)
    if kind == 'hann':
        return np.hanning(n)
    if kind == 'hamming':
        return np.hamming(n)
    if kind == 'flattop':
        t = 2*np.pi*np.arange(n)/(n-1)
        return (0.21557895 - 0.41663158*np.cos(t) + 0.277263158*np.cos(2*t)
                - 0.083578947*np.cos(3*t) + 0.006947368*np.cos(4*t))
    raise ValueError('unknown window')


def spectrum(data, fs, kind='hann', remove_dc=True):
    """Peak amplitude with coherent-gain correction; PSD with power correction."""
    x = _signal(data, fs)
    n = x.size
    w = window(n, kind)
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        y = x-x.mean() if remove_dc else x
        if remove_dc and np.all(x == x[0]):
            y = np.zeros_like(x)
        z = np.fft.rfft(y*w)
        mag = np.abs(z)
        weights = np.full(len(z), 2.0)
        weights[0] = 1
        if n % 2 == 0:
            weights[-1] = 1
        amplitude = mag / w.sum() * weights
        psd = mag**2 / (fs*np.dot(w,w)) * weights
        f = np.arange(len(z),dtype=float)*(fs/n)
    if fs/n <= 0 or not all(np.isfinite(a).all() for a in (amplitude, psd, f)):
        raise ValueError('nonrepresentable spectral result')
    return f, amplitude, psd


def observed_geometry(n, fs):
    """Shape inferred from token 0x06000629; n>=4 is a lab constraint."""
    if not isinstance(n, int) or n < 4 or n & (n-1):
        raise ValueError('power-of-two length >=4 required')
    if not math.isfinite(fs) or fs <= 0:
        raise ValueError('invalid sample rate')
    lines = n*25//64
    span = fs*25/64
    return lines, span, span/lines


def observed_spectrum_candidate(data, fs, hann=False):
    """Numerical candidate for the selected IL path, NOT a compatibility guarantee.

    Uses NumPy rather than the original float32 FFT; assumes sample interval=1/fs.
    For other window IDs and other overloads no equivalence is asserted.
    """
    x = _signal(data, fs)
    lines, span, step = observed_geometry(len(x), fs)
    if not isinstance(hann, bool):
        raise ValueError('explicit Hann flag required')
    with np.errstate(over='raise',invalid='raise'):
        y = x.astype(np.float32)
        if hann:
            y = (y * window(len(x)).astype(np.float32)).astype(np.float32)
        a = (np.abs(np.fft.rfft(y)[:lines])*math.sqrt(2)/len(x)*(2 if hann else 1)).astype(np.float32)
    if not np.isfinite(a).all():
        raise ValueError('nonrepresentable magnitude')
    return np.arange(lines)*step, a, span
