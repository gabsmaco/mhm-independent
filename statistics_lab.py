"""Offline numerical comparison lab. Not a validated replacement for the vendor binary.
Compatibility hypotheses apply to finite, moderate-sized inputs only.
"""
import math
import struct


def _f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def _values(data, single=False):
    x = [float(v) for v in data]
    if not x or not all(math.isfinite(v) for v in x):
        raise ValueError('Sinal vazio ou nao finito')
    if single:
        x = [_f32(v) for v in x]
    return x


def _bounds(x, start, count):
    if not isinstance(start, int) or not isinstance(count, int) or start < 0 or count < 0:
        raise ValueError('Intervalo invalido')
    if start == 0 and count == 0:
        count = len(x)
    count = min(count, len(x) - start)
    if count < 1:
        raise ValueError('Intervalo vazio')
    return count


def _totals(x):
    total = squares = 0.0
    for v in x:
        total += v
        squares += v*v
    return total, squares


def _sqrt(x):
    return math.sqrt(x) if x >= 0 else float('nan')


def standard_stats(data):
    """Independent conventional definitions, with centered population moments."""
    x = _values(data)
    n = len(x)
    mean = math.fsum(x)/n
    d = [v-mean for v in x]
    m2 = math.fsum(v*v for v in d)/n
    rms = math.sqrt(math.fsum(v*v for v in x)/n)
    peak = max(abs(v) for v in x)
    return dict(mean=mean, rms=rms, rms_ac=math.sqrt(m2), peak=peak,
                peak_to_peak=max(x)-min(x), crest=peak/rms if rms else None,
                std_sample=math.sqrt(m2*n/(n-1)) if n>1 else None,
                excess_kurtosis=math.fsum(v**4 for v in d)/n/m2**2-3 if m2 else None)


def observed_rms(data, start=0, count=0, remove_dc=False):
    """Hypothesis from token 030e; start changes count but not the sampled prefix."""
    x = _values(data)
    n = _bounds(x,start,count)
    s,q = _totals(x[:n])
    return _sqrt((q-n*(s/n)*(s/n))/n if remove_dc else q/n)


def observed_stddev(data, start=0, count=0, mode='float64'):
    """Tokens 0308/030a/030c; mode selects the array access observed in IL."""
    if mode not in ('float64','float32','int32'):
        raise ValueError('Tipo invalido')
    x = _values(data, mode=='float32')
    if mode=='int32' and any(v!=int(v) or not -2**31<=v<2**31 for v in x):
        raise ValueError('Esperado int32')
    n = _bounds(x,start,count)
    first = start if mode=='float64' else 0
    s,q = _totals(x[first:first+n]); m=s/n
    return _sqrt((q-n*m*m)/(n-1)) if n>1 else 0.0


def observed_moments(data):
    """Token 0322: sample SD in denominator; excess kurtosis."""
    x = _values(data); n = len(x); mean = _totals(x)[0]/n
    d = [v-mean for v in x]; s2 = sum(v*v for v in d)
    if s2==0:
        return float('nan'),float('nan')
    sd = math.sqrt(s2/(n-1))
    return sum(v**3 for v in d)/n/sd**3, sum(v**4 for v in d)/n/sd**4-3


def observed_waveform(data, keep_dc=True):
    """Tokens 0021/0023: peak may be centered, RMS never is; float32 outputs."""
    x = _values(data,True); s,q = _totals(x); n = len(x)
    lo,hi = min(x),max(x)
    if not keep_dc:
        lo,hi = _f32(lo-s/n),_f32(hi-s/n)
    return dict(peak=_f32(max(-lo,hi)),peak_to_peak=_f32(hi-lo),rms=_f32(math.sqrt(q/n)))


def observed_remove_dc(data,start=0,count=0):
    """Token 0327; return a copy for safety (original mutates input)."""
    x = _values(data,True); n = _bounds(x,start,count)
    mean = _f32(_totals(x[start:start+n])[0]/n)
    x[start:start+n] = [_f32(v-mean) for v in x[start:start+n]]
    return x


def observed_rss(data, origin, step, low, high):
    """Token 0314: inclusive truncated indices and RSS. Reject ambiguous ranges."""
    x = _values(data,True)
    if not all(math.isfinite(v) for v in (origin,step,low,high)) or step<=0:
        raise ValueError('Eixo invalido')
    a=max(0,int((low-origin)/step)); b=min(len(x)-1,int((high-origin)/step))
    if a>b:
        raise ValueError('Faixa vazia')
    return math.sqrt(_totals(x[a:b+1])[1]),a,b-a+1
