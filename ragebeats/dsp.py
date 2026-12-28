"""Low-level sound building blocks. Mono signals are (n,), stereo are (n, 2)."""
import numpy as np
from numba import njit
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

SR = 44100


def midi_hz(m):
    return 440.0 * 2.0 ** ((np.asarray(m, float) - 69) / 12)


@njit(cache=True)
def _saw(freq, phase):
    out = np.empty(len(freq))
    p = phase
    for i in range(len(freq)):
        dt = freq[i] / 44100.0
        v = 2 * p - 1
        if p < dt:
            t = p / dt
            v -= t + t - t * t - 1
        elif p > 1 - dt:
            t = (p - 1) / dt
            v -= t * t + t + t + 1
        out[i] = v
        p += dt
        if p >= 1:
            p -= 1
    return out


def saw(freq, phase=0.0):
    """Band-limited (polyBLEP) saw; freq is an array so it can glide."""
    return _saw(np.asarray(freq, float), float(phase))


def sine(freq, phase=0.0):
    return np.sin(2 * np.pi * (np.cumsum(freq) / SR + phase))


def supersaw(freq, rng, voices=7, detune=0.18, width=1.0):
    """Detuned saw stack; detune is the outer spread in semitones."""
    out = np.zeros((len(freq), 2))
    for off in np.linspace(-1, 1, voices):
        v = saw(freq * 2 ** (off * detune / 12), rng.random())
        pan = 0.5 + 0.5 * width * off * rng.choice([-1, 1])
        out[:, 0] += v * np.cos(pan * np.pi / 2)
        out[:, 1] += v * np.sin(pan * np.pi / 2)
    return out / np.sqrt(voices)


@njit(cache=True)
def _svf(x, cutoff, res):
    out = np.empty_like(x)
    ic1 = ic2 = 0.0
    k = 2 - 2 * res
    for i in range(len(x)):
        g = np.tan(np.pi * min(cutoff[i], 20000.0) / 44100.0)
        a1 = 1 / (1 + g * (g + k))
        a2 = g * a1
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + g * a2 * v3
        ic1 = 2 * v1 - ic1
        ic2 = 2 * v2 - ic2
        out[i] = v2
    return out


def lowpass(x, cutoff, res=0.1):
    """Resonant low-pass whose cutoff can move over time."""
    c = np.broadcast_to(np.asarray(cutoff, float), (len(x),)).copy()
    if x.ndim == 1:
        return _svf(x, c, res)
    return np.column_stack([_svf(x[:, i].copy(), c, res) for i in range(x.shape[1])])


def butter_filter(x, kind, hz, order=2):
    return sosfilt(butter(order, hz, kind, fs=SR, output="sos"), x, axis=0)


def highpass(x, hz, order=2):
    return butter_filter(x, "highpass", hz, order)


def shelf(x, hz, gain_db, kind="high"):
    band = butter_filter(x, "highpass" if kind == "high" else "lowpass", hz, 1)
    return x + band * (10 ** (gain_db / 20) - 1)


def env(n, attack, decay, sustain, release, hold):
    """ADSR in seconds. hold is when the key is let go."""
    t = np.arange(n) / SR
    e = np.where(t < attack, t / max(attack, 1e-4),
                 sustain + (1 - sustain) * np.exp(-(t - attack) / max(decay, 1e-4)))
    return e * np.where(t > hold, np.exp(-(t - hold) / max(release, 1e-4)), 1.0)


def distort(x, drive_db, mode="tanh", mix=1.0):
    """Level-matched distortion, oversampled so it growls instead of fizzing."""
    if drive_db <= 0 or mix <= 0:
        return x
    peak = np.max(np.abs(x)) + 1e-9
    up = resample_poly((x / peak * 10 ** (drive_db / 20)).astype(np.float32), 2, 1, axis=0)
    if mode == "fold":
        up = np.sin(up * np.pi / 2)
    elif mode == "hard":
        up = np.clip(up, -1, 1)
    else:
        up = np.tanh(up)
    wet = resample_poly(up, 1, 2, axis=0).astype(float)[: len(x)]
    return x * (1 - mix) + wet * mix * peak


def bitcrush(x, bits, hold):
    q = 2 ** (bits - 1)
    idx = (np.arange(len(x)) // hold) * hold
    return np.round(x[idx] * q) / q


def ringmod(x, hz, mix):
    m = np.sin(2 * np.pi * hz * np.arange(len(x)) / SR)
    return x * (1 - mix) + x * (m[:, None] if x.ndim == 2 else m) * mix


def delay(x, seconds, feedback=0.35, mix=0.25, taps=5):
    """Ping-pong delay with darker repeats."""
    d = int(seconds * SR)
    out, tap = x.copy(), x
    for k in range(1, taps + 1):
        if d * k >= len(x):
            break
        tap = butter_filter(tap, "lowpass", 5000, 1)[:, ::-1]
        out[d * k:] += tap[: len(x) - d * k] * mix * feedback ** (k - 1)
    return out


def reverb(x, rng, seconds=1.6, mix=0.2):
    n = int(seconds * SR)
    ir = rng.standard_normal((n, 2)) * np.exp(-6 * np.arange(n) / n)[:, None]
    ir = highpass(butter_filter(ir, "lowpass", 7500, 1), 350)
    ir /= np.sqrt(np.sum(ir ** 2, axis=0))
    wet = np.column_stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in (0, 1)])
    return x + wet * mix


def to_stereo(x, pan=0.0):
    a = (pan + 1) * np.pi / 4
    return np.column_stack([x * np.cos(a), x * np.sin(a)]) * np.sqrt(2)


def widen(x, amount):
    """Boost the stereo difference above 300 Hz; lows stay centred."""
    side = highpass((x[:, 0] - x[:, 1]) / 2, 300)
    return x + np.column_stack([side, -side]) * amount


def level(x, rms):
    """Scale so the parts that are actually playing sit at a given RMS."""
    w = SR // 10
    k = len(x) // w * w
    r = np.sqrt(np.mean(x[:k].reshape(k // w, -1) ** 2, axis=1))
    active = r[r > r.max() * 0.1]
    return x * rms / (np.sqrt(np.mean(active ** 2)) + 1e-9) if r.max() > 0 else x


def add(buf, sound, at, gain=1.0):
    """Mix a sound into a stereo buffer starting at sample `at`."""
    if sound.ndim == 1:
        sound = to_stereo(sound)
    at = int(at)
    end = min(len(buf), at + len(sound))
    if 0 <= at < end:
        buf[at:end] += sound[: end - at] * gain


def clip_master(x, target_lufs, ceiling=0.97):
    """Push into a soft-then-hard clipper until the mix reaches target loudness."""
    import pyloudnorm
    meter = pyloudnorm.Meter(SR)
    x = x / (np.max(np.abs(x)) + 1e-9)

    def run(db):
        y = x * 10 ** (db / 20)
        k = 0.7
        a = np.abs(y)
        y = np.where(a > k, np.sign(y) * (k + (1 - k) * np.tanh((a - k) / (1 - k))), y)
        return y * ceiling

    lo, hi = -6.0, 30.0
    for _ in range(12):
        mid = (lo + hi) / 2
        if meter.integrated_loudness(run(mid)) < target_lufs:
            lo = mid
        else:
            hi = mid
    return run(hi), hi
