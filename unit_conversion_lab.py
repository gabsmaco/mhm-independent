"""Independent linear physical conversions; no proprietary unit-ID assumptions.
Spectral conversion uses explicit single-sided amplitude convention, not PSD.
"""
import math
import numpy as np

# Dimensions: derivative order relative to displacement, SI scale.
UNITS = {'m': (0,1.), 'mm': (0,1e-3), 'um': (0,1e-6), 'in': (0,.0254),
         'mil': (0,2.54e-5), 'm/s': (1,1.), 'mm/s': (1,1e-3),
         'in/s': (1,.0254), 'm/s^2': (2,1.), 'g': (2,9.80665),
         'in/s^2': (2,.0254), 'Hz': (3,1.), 'kHz': (3,1000.),
         'cpm': (3,1/60.), 'rpm': (3,1/60.)}


def unit_info(unit):
    if not isinstance(unit,str) or unit not in UNITS:
        raise ValueError('explicit recognized unit required')
    return UNITS[unit]


def real_values(values):
    a = np.asarray(values)
    if np.iscomplexobj(a): raise ValueError('real values required')
    a = np.asarray(a, dtype=float)
    if not np.isfinite(a).all(): raise ValueError('nonfinite input')
    return a


def convert_linear(values, source, target):
    order, scale = unit_info(source); to_order, to_scale = unit_info(target)
    if order != to_order: raise ValueError('incompatible dimensions; frequency required')
    with np.errstate(over='ignore', invalid='ignore'):
        result = real_values(values) * (scale/to_scale)
    if not np.isfinite(result).all(): raise ValueError('nonfinite result')
    return result


def convert_spectrum(frequency_hz, amplitude, source, target, *, dc='reject', minimum_hz=0.):
    """Convert magnitudes via (2*pi*f)**order; integration has undefined DC.
    No phase, leakage, window, filter or amplitude-mode adjustment. Explicit
    minimum_hz suppresses bins below that frequency, not a physical filter.
    """
    order, scale = unit_info(source); to_order, to_scale = unit_info(target)
    if max(order,to_order)>2: raise ValueError('vibration units required')
    if dc not in ('reject','zero'): raise ValueError('unsupported DC policy')
    if not math.isfinite(minimum_hz) or minimum_hz < 0: raise ValueError('invalid minimum frequency')
    f,a=real_values(frequency_hz),real_values(amplitude)
    if f.ndim!=1 or a.shape!=f.shape or not f.size or np.any(f<0) or np.any(np.diff(f)<=0) or np.any(a<0):
        raise ValueError('invalid frequency or magnitude vector')
    delta=to_order-order
    if delta<0 and dc=='reject' and np.any((f==0)&(a!=0)):
        raise ValueError('nonzero DC cannot be integrated')
    keep=f>=minimum_hz
    if delta<0: keep &= f>0
    result=np.zeros_like(a)
    with np.errstate(over='ignore',divide='ignore',invalid='ignore',under='ignore'):
        result[keep]=a[keep]*(scale/to_scale)*(2*math.pi*f[keep])**delta
    if not np.isfinite(result).all(): raise ValueError('nonfinite result')
    return result


def sinusoidal_mode(values, source, target):
    """Only sinusoidal amplitudes; not a general waveform RMS/peak relationship."""
    scales={'peak':1.,'rms':math.sqrt(2.),'peak_to_peak':.5}
    if source not in scales or target not in scales: raise ValueError('unknown amplitude convention')
    a=real_values(values)
    if np.any(a<0): raise ValueError('negative magnitude')
    with np.errstate(over='ignore',invalid='ignore'):
        out=a*(scales[source]/scales[target])
    if not np.isfinite(out).all(): raise ValueError('nonfinite result')
    return out
