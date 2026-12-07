"""Independent offline vibration DSP. No original DLLs or proprietary IDs.
Centered FIR is not a causal streaming filter. FFT conversion assumes a periodic
record and returns a zero-mean antiderivative, not an absolute position.
"""
import math
import numpy as np
from unit_conversion_lab import unit_info, real_values


def _rate(fs):
    fs = float(fs)
    if not math.isfinite(fs) or fs <= 0 or fs / 2 == 0:
        raise ValueError('invalid sampling rate')
    return fs


def _wave(values):
    x = real_values(values)
    if x.ndim != 1 or x.size < 3:
        raise ValueError('one-dimensional waveform of at least three samples required')
    return x


def design_fir(fs, kind, cutoff, taps=101):
    """Odd-length Hamming windowed-sinc FIR. Normalize at DC, Nyquist or band center.
    Cutoff is the ideal sinc cutoff (~half amplitude for a sufficiently wide band).
    Very narrow passbands and transitions may require more taps.
    """
    fs = _rate(fs)
    if isinstance(taps, (bool, np.bool_)) or not isinstance(taps, (int, np.integer)) or not 3 <= taps <= 4095 or taps % 2 == 0:
        raise ValueError('odd integer taps between 3 and 4095 required')
    c = real_values(cutoff)
    if kind in ('lowpass','highpass') and c.ndim == 0:
        edges = [float(c)]
    elif kind == 'bandpass' and c.shape == (2,):
        edges = list(c)
    else:
        raise ValueError('invalid filter kind or cutoff shape')
    if not all(0 < f < fs/2 for f in edges) or (len(edges)==2 and edges[0]>=edges[1]):
        raise ValueError('cutoffs must be ordered inside Nyquist')
    k = np.arange(taps, dtype=float) - taps//2
    w = np.hamming(taps)
    def low(f):
        q = 2*(f/fs)
        h = q*np.sinc(q*k)*w
        gain = h.sum()
        if not np.isfinite(gain) or abs(gain)<1e-14:
            raise ValueError('degenerate lowpass design')
        return h/gain
    if kind == 'lowpass':
        h = low(edges[0]); center = 0.
    elif kind == 'highpass':
        h = -low(edges[0]); h[taps//2] += 1.; center = .5
    else:
        h = low(edges[1])-low(edges[0]); center = (edges[0]/fs+edges[1]/fs)/2
    gain = np.dot(h,np.cos(2*np.pi*center*k))
    if not np.isfinite(gain) or abs(gain)<1e-12:
        raise ValueError('degenerate filter design; increase taps or change cutoff')
    return h/gain


def apply_fir(values, coefficients, *, boundary='reflect'):
    """Centered, symmetric FIR with explicit edge extension; same length as input.
    First/last half-length samples depend on the chosen boundary.
    """
    x = _wave(values); h = real_values(coefficients)
    if h.ndim!=1 or not 3<=h.size<=4095 or h.size%2==0 or not np.allclose(h,h[::-1],rtol=1e-12,atol=1e-15):
        raise ValueError('odd symmetric FIR required')
    if x.size<h.size:
        raise ValueError('waveform shorter than filter')
    if boundary not in ('reflect','wrap','constant'):
        raise ValueError('invalid boundary')
    m=h.size//2
    with np.errstate(over='ignore',invalid='ignore'):
        y=np.convolve(np.pad(x,m,mode=boundary),h,mode='valid')
    if not np.isfinite(y).all():
        raise ValueError('nonfinite filter output')
    return y


def convert_waveform(values, fs, source, target, *, dc='reject', nyquist='reject', minimum_hz=0.):
    """Periodic FFT conversion with complex phase; no padding/window or proprietary filter.
    DC integration: reject significant mean or explicitly zero it. Odd derivative
    order at the even-record Nyquist bin is ambiguous for real samples: reject or
    explicitly zero. Numerical significance uses 64 eps relative to peak spectrum.
    minimum_hz is a hard spectral mask, not a smooth physical highpass.
    """
    fs = _rate(fs); x = _wave(values)
    a, scale = unit_info(source); b, target_scale = unit_info(target)
    if max(a,b)>2: raise ValueError('vibration units required')
    if dc not in ('reject','zero') or nyquist not in ('reject','zero'):
        raise ValueError('invalid DC or Nyquist policy')
    minimum_hz = float(minimum_hz)
    if not math.isfinite(minimum_hz) or not 0<=minimum_hz<=fs/2:
        raise ValueError('invalid minimum frequency')
    delta=b-a
    with np.errstate(over='ignore',invalid='ignore',divide='ignore',under='ignore'):
        z=np.fft.rfft(x)
        if not np.isfinite(z).all(): raise ValueError('nonfinite transform')
        tol=64*np.finfo(float).eps*np.max(np.abs(z))
        f=np.fft.rfftfreq(x.size,d=1/fs)
        if not np.isfinite(f).all() or not np.all(np.diff(f)>0):
            raise ValueError('invalid FFT frequency grid')
        if delta<0 and dc=='reject' and abs(z[0])>tol:
            raise ValueError('nonzero DC cannot be integrated')
        if x.size%2==0 and delta%2 and nyquist=='reject' and abs(z[-1])>tol:
            raise ValueError('odd-order Nyquist conversion ambiguous')
        keep=f>=minimum_hz
        if delta!=0: keep[0]=False
        if x.size%2==0 and delta%2: keep[-1]=False
        out=np.zeros_like(z)
        if delta==0:
            out[keep]=z[keep]*(scale/target_scale)
        else:
            out[keep]=z[keep]*(scale/target_scale)*(2j*np.pi*f[keep])**delta
        y=np.fft.irfft(out,n=x.size)
    if not np.isfinite(y).all(): raise ValueError('nonfinite conversion result')
    return y
