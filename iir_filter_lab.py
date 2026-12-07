"""Independent causal Butterworth SOS filters (NumPy only), with explicit state.
No equivalence to original coefficients or initialization is claimed.
"""
import math
import numpy as np
from unit_conversion_lab import real_values
from waveform_filter_lab import _rate


def _sections(sos):
    s = real_values(sos)
    if s.ndim != 2 or s.shape[1] != 6 or not 1 <= len(s) <= 8 or np.any(s[:,3] != 1):
        raise ValueError('normalized SOS required (1 to 8 sections)')
    for row in s:
        if np.max(np.abs(np.roots(row[3:]))) >= 1:
            raise ValueError('unstable or marginal section')
    return s


def design_iir(fs, kind, cutoff, order=4):
    """Even-order low/high Butterworth; bandpass is HP then LP, order per edge.
    Digital cutoffs via bilinear transform, -3 dB per isolated edge.
    """
    fs = _rate(fs)
    if isinstance(order, (bool,np.bool_)) or not isinstance(order,(int,np.integer)) or order not in (2,4,6,8):
        raise ValueError('order must be 2, 4, 6 or 8')
    c = real_values(cutoff)
    if kind == 'bandpass' and c.shape == (2,) and 0 < c[0] < c[1] < fs/2:
        return _sections(np.vstack([design_iir(fs,'highpass',c[0],order),design_iir(fs,'lowpass',c[1],order)]))
    if kind not in ('lowpass','highpass') or c.ndim != 0 or not 0 < float(c) < fs/2:
        raise ValueError('invalid cutoff or kind')
    w = 2*math.pi*(float(c)/fs)
    # sin-half-angle avoids cancellation near endpoints.
    u, v = math.sin(w/2), math.cos(w/2)
    rows=[]
    for k in range(order//2):
        q=1/(2*math.cos(math.pi*(2*k+1)/(2*order)))
        alpha=math.sin(w)/(2*q)
        a0=1+alpha
        gain=(u*u if kind=='lowpass' else v*v)/a0
        rows.append([gain, (2 if kind=='lowpass' else -2)*gain,gain,1.,-2*math.cos(w)/a0,(1-alpha)/a0])
    return _sections(rows)


def response_iir(sos, fs, frequencies):
    s=_sections(sos); fs=_rate(fs); f=real_values(frequencies)
    if f.ndim!=1 or np.any(f<0) or np.any(f>fs/2): raise ValueError('invalid frequency vector')
    z=np.exp(-2j*np.pi*(f/fs)); h=np.ones(f.shape,dtype=complex)
    with np.errstate(over='ignore',divide='ignore',invalid='ignore'):
        for b0,b1,b2,_,a1,a2 in s:
            h*= (b0+b1*z+b2*z*z)/(1+a1*z+a2*z*z)
    if not np.isfinite(h).all(): raise ValueError('nonfinite response')
    return h


def apply_iir(values,sos,*,state=None):
    """Causal direct-form II transposed. Zero initial state unless supplied.
    Returns (output, final state), which permits exact block continuation.
    Start-up transients are not removed; input and state are never mutated.
    """
    x=real_values(values); s=_sections(sos)
    if x.ndim!=1 or not x.size: raise ValueError('nonempty waveform required')
    zi=np.zeros((len(s),2)) if state is None else real_values(state).copy()
    if zi.shape!=(len(s),2): raise ValueError('invalid state shape')
    y=x.copy()
    with np.errstate(over='ignore',invalid='ignore'):
        for j,(b0,b1,b2,_,a1,a2) in enumerate(s):
            d1,d2=zi[j]
            for i,val in enumerate(y):
                out=b0*val+d1
                d1,d2=b1*val-a1*out+d2,b2*val-a2*out
                y[i]=out
            zi[j]=d1,d2
    if not np.isfinite(y).all() or not np.isfinite(zi).all(): raise ValueError('nonfinite output or state')
    return y,zi
