"""Read-only plot navigation and theoretical frequency overlays (not diagnosis)."""
import math
import numpy as np
from mechanical_fault_lab import bearing_frequencies, harmonics


def zoom_indices(x, bounds, fraction, factor):
    """Inclusive bin bounds, anchored at a fraction of the current x range."""
    a,b=bounds
    if not (0<=a<=b<len(x)) or not math.isfinite(fraction) or not math.isfinite(factor) or factor<=0:
        raise ValueError('invalid zoom')
    if b==a: return a,b
    fraction=max(0.,min(1.,fraction))
    span=max(1,min(len(x)-1,round((b-a)*factor)))
    start=max(0,min(len(x)-1-span,round(a+fraction*((b-a)-span))))
    return start,start+span


def nearest_visible_bin(x,bounds,fraction):
    a,b=bounds
    if not 0<=a<=b<len(x) or not math.isfinite(fraction): raise ValueError('invalid cursor')
    target=float(x[a])+max(0.,min(1.,fraction))*(float(x[b])-float(x[a]))
    return a+int(np.argmin(np.abs(x[a:b+1]-target)))


def frequency_markers(rpm, count, elements='', ball='', pitch='', angle='0'):
    """Manual geometry only; never infer RPM from dominant peak."""
    rpm=float(rpm); count=int(count)
    if not math.isfinite(rpm) or rpm<=0 or not 1<=count<=10: raise ValueError('invalid rpm/count')
    supplied=[bool(str(v).strip()) for v in (elements,ball,pitch)]
    if any(supplied) and not all(supplied): raise ValueError('incomplete geometry')
    base={'1X':rpm/60}
    if all(supplied):
        f=bearing_frequencies(rpm,int(elements),float(ball),float(pitch),float(angle)); base.update({k:v for k,v in f.items() if k!='shaft'})
    return [(f'{i}X' if k=='1X' else f'{k} ×{i}',float(v),k) for k,f in base.items() for i,v in enumerate(harmonics(f,count),1)]


def cursor_markers(carrier, spacing, side_count, harmonic_count):
    """Manual carrier, symmetric sidebands about the carrier, and its harmonics.
    Zero/negative frequencies are omitted. Coincident frequencies remain distinct.
    Counts are bounded for rendering; frequencies are theoretical, not peak matches.
    """
    f=float(carrier); d=float(spacing); n=int(side_count); h=int(harmonic_count)
    if not (math.isfinite(f) and f>0 and math.isfinite(d) and d>0 and 0<=n<=10 and 1<=h<=10):
        raise ValueError('invalid carrier/spacing/count')
    if str(side_count).strip() != str(n) or str(harmonic_count).strip() != str(h):
        raise ValueError('integer counts required')
    if not math.isfinite(f*h): raise ValueError('unrepresentable harmonic')
    out=[('Portadora' if i==1 else f'H{i}',float(v),'harmonic') for i,v in enumerate(harmonics(f,h),1)]
    for i in range(-n,n+1):
        if not i: continue
        v=f+i*d
        if not math.isfinite(v): raise ValueError('unrepresentable sideband')
        if v>0: out.append((f'BL {i:+d}',v,'sideband'))
    return sorted(out,key=lambda item:item[1])
