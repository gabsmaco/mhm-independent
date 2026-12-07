"""Independent kinematic frequencies and spectral matching; not a diagnosis.
Assumes stationary outer ring, rotating inner ring, ideal rolling/no slip.
"""
import math
import numpy as np
from unit_conversion_lab import real_values


def _positive(x):
    x=float(x)
    if not math.isfinite(x) or x<=0: raise ValueError('positive finite value required')
    return x


def _count(n,minimum=1,maximum=100000):
    if isinstance(n,(bool,np.bool_)) or not isinstance(n,(int,np.integer)) or not minimum<=n<=maximum:
        raise ValueError('invalid integer count')
    return int(n)


def bearing_frequencies(rpm, rolling_elements, ball_diameter, pitch_diameter, contact_angle_deg=0):
    fr=_positive(rpm)/60; n=_count(rolling_elements,2); d=_positive(ball_diameter); D=_positive(pitch_diameter)
    a=float(contact_angle_deg)
    if d>=D or not math.isfinite(a) or not 0<=a<90: raise ValueError('invalid bearing geometry')
    ratio=d/D; c=ratio*math.cos(math.radians(a))
    if not 0<ratio<1 or fr<=0: raise ValueError('unrepresentable geometry')
    result={'shaft':fr,'FTF':fr*(1-c)/2,'BPFO':n*fr*(1-c)/2,'BPFI':n*fr*(1+c)/2,'BSF':fr*(1-c*c)/(2*ratio)}
    if not all(math.isfinite(v) and v>0 for v in result.values()): raise ValueError('unrepresentable frequency')
    return result


def gear_frequencies(rpm, driving_teeth, driven_teeth):
    fr=_positive(rpm)/60; n=_count(driving_teeth); m=_count(driven_teeth)
    mesh=fr*n; driven=mesh/m
    if not all(math.isfinite(v) and v>0 for v in (fr,mesh,driven)): raise ValueError('unrepresentable frequency')
    return {'driving_shaft':fr,'driven_shaft':driven,'gear_mesh':mesh}


def harmonics(fundamental_hz, count=5):
    f=_positive(fundamental_hz); n=_count(count,1,1000)
    out=np.arange(1,n+1,dtype=float)*f
    if not np.isfinite(out).all(): raise ValueError('unrepresentable frequency')
    return out


def sidebands(carrier_hz, spacing_hz, count=3):
    f=_positive(carrier_hz); d=_positive(spacing_hz); n=_count(count,1,1000)
    out=f+np.arange(-n,n+1,dtype=float)*d
    if not np.isfinite(out).all(): raise ValueError('unrepresentable frequency')
    return out[out>0]


def match_peak(frequency_hz, amplitude, target_hz, tolerance_hz):
    """Largest bin within tolerance. No interpolation, SNR or alarm threshold.
    Returns None outside observed positive-frequency bins or with no match.
    A matched bin alone is not evidence that a fault exists.
    """
    f=real_values(frequency_hz); a=real_values(amplitude); target=_positive(target_hz); tol=_positive(tolerance_hz)
    if f.ndim!=1 or not f.size or a.shape!=f.shape or np.any(f<0) or np.any(np.diff(f)<=0) or np.any(a<0):
        raise ValueError('invalid spectrum')
    if target>f[-1] or target<f[0]: return None
    idx=np.flatnonzero((f>0)&(np.abs(f-target)<=tol))
    if not idx.size: return None
    i=int(idx[np.argmax(a[idx])])
    return {'target_hz':target,'bin_hz':float(f[i]),'amplitude':float(a[i]),'error_hz':float(f[i]-target)}
