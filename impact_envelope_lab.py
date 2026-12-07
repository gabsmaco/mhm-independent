"""Independent offline envelope and impact peak detection (NumPy only).
Not PeakVue; no original hardware sampling or proprietary coefficients assumed.
FFT Hilbert assumes a periodic record. FIR edge extension does not remove this
assumption; inspect edge artefacts before interpreting a result.
"""
import numpy as np
from waveform_filter_lab import _rate, _wave, design_fir, apply_fir
from spectrum_lab import spectrum
from mechanical_fault_lab import _count


def analytic_signal(values):
    """Discrete analytic signal; DC and even-length Nyquist kept once."""
    x = _wave(values)
    n = len(x)
    h = np.zeros(n)
    h[0] = 1.
    h[1:(n+1)//2] = 2.
    if n % 2 == 0:
        h[n//2] = 1.
    with np.errstate(over='ignore', invalid='ignore'):
        z = np.fft.ifft(np.fft.fft(x)*h)
    if not np.isfinite(z).all():
        raise ValueError('nonfinite analytic signal')
    return z


def envelope(values):
    """Hilbert magnitude, in the same units as the input."""
    with np.errstate(over='ignore', invalid='ignore'):
        out = np.abs(analytic_signal(values))
    if not np.isfinite(out).all():
        raise ValueError('nonfinite envelope')
    return out


def envelope_analysis(values, fs, band, *, taps=101, boundary='reflect',
                      window='hann', trim=0):
    """Centered FIR bandpass then Hilbert envelope and AC envelope spectrum.
    trim removes samples from BOTH ends after demodulation. It does not guarantee
    absence of edge artefacts. Frequency spacing is fs/(N-2*trim).
    Returns filtered, envelope (both full length), trim and f/amplitude/PSD.
    No resampling or implicit unit conversion.
    """
    fs = _rate(fs); x = _wave(values)
    trim = _count(trim,0,len(x))
    if len(x)-2*trim < 4:
        raise ValueError('too few retained samples')
    y = apply_fir(x,design_fir(fs,'bandpass',band,taps),boundary=boundary)
    env = envelope(y)
    kept = env[trim:len(env)-trim]
    f,a,p = spectrum(kept,fs,kind=window,remove_dc=True)
    return {'filtered':y,'envelope':env,'trim':trim,'frequency_hz':f,
            'amplitude_peak':a,'psd':p}


def impact_blocks(values, fs, block_samples, *, tail='reject'):
    """Absolute peak per nonoverlapping block, not an antialiased decimator.
    Each peak is timestamped at its original sample (first on ties).
    Incomplete final block rejected or explicitly discarded, never zero padded.
    Effective block rate describes regular block starts, not peak timestamps.
    Input should be externally band-filtered when appropriate.
    """
    x = _wave(values); fs = _rate(fs)
    b = _count(block_samples,1,len(x))
    if tail not in ('reject','drop'):
        raise ValueError('invalid tail policy')
    n,rem = divmod(len(x),b)
    if rem and tail == 'reject':
        raise ValueError('incomplete final block')
    v = x[:n*b].reshape(n,b)
    starts = np.arange(n,dtype=np.int64)*b
    offset = np.argmax(np.abs(v),axis=1)
    idx = starts+offset
    rates = fs/b
    with np.errstate(over='ignore',invalid='ignore'):
        t = idx/fs
        start_t = starts/fs
    if rates<=0 or not np.isfinite(t).all() or not np.isfinite(start_t).all():
        raise ValueError('unrepresentable time grid')
    return {'absolute_peak':np.abs(x[idx]),'signed_peak':x[idx].copy(),
            'peak_sample':idx,'peak_time_s':t,'block_start_s':start_t,
            'block_rate_hz':rates,'discarded_samples':rem}


def impact_spectrum(values, fs, block_samples, *, tail='reject', window='hann'):
    """Spectrum of the uniformly indexed block peak series (AC component).
    Nonlinear peak picking can generate aliases and harmonics. Not raw waveform
    spectrum; its Nyquist limit is the block rate / 2.
    """
    r = impact_blocks(values,fs,block_samples,tail=tail)
    f,a,p = spectrum(r['absolute_peak'],r['block_rate_hz'],kind=window,remove_dc=True)
    return dict(r,frequency_hz=f,amplitude_peak=a,psd=p)
