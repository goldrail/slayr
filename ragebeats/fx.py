"""Producer effects: the squelch chain, multiband squash, rhythm gates, tape stops."""
import numpy as np
from numba import njit
from scipy.signal import istft, stft
from .dsp import SR, _svf, butter_filter, distort


def resonant_wobble(x, rate, low, high, res, rng):
    """A sharp filter sweeping fast enough to turn into texture."""
    t = np.arange(len(x)) / SR
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * rate * t + rng.random() * 6)
    cut = low * (high / low) ** lfo
    return np.column_stack([_svf(x[:, c].copy(), cut, res) for c in (0, 1)])


@njit(cache=True)
def _allpass(x, coef, stages, feedback):
    z = np.zeros(stages)
    out = np.empty_like(x)
    last = 0.0
    for i in range(len(x)):
        y = x[i] + last * feedback
        for s in range(stages):
            v = -coef[i] * y + z[s]
            z[s] = y + coef[i] * v
            y = v
        last = y
        out[i] = x[i] + y
    return out


def phaser(x, seconds_per_cycle, feedback=0.75, low=180, high=1800):
    t = np.arange(len(x)) / SR
    hz = low * (high / low) ** (0.5 + 0.5 * np.sin(2 * np.pi * t / seconds_per_cycle))
    g = np.tan(np.pi * hz / SR)
    coef = (1 - g) / (1 + g)
    return np.column_stack([_allpass(x[:, c].copy(), coef, 6, feedback) for c in (0, 1)]) * 0.5


def spectral_gate(x, keep=0.25, size=128):
    """Tiny-window spectral gate: only the strongest slices of each instant survive."""
    out = []
    for c in (0, 1):
        _, _, z = stft(x[:, c], SR, nperseg=size, noverlap=size * 3 // 4)
        mag = np.abs(z)
        z = np.where(mag > keep * mag.max(axis=0, keepdims=True), z, 0)
        z[:, mag.max(axis=0) < 0.02 * mag.max()] = 0
        out.append(istft(z, SR, nperseg=size, noverlap=size * 3 // 4)[1])
    y = np.column_stack(out)
    return np.vstack([y, np.zeros((max(0, len(x) - len(y)), 2))])[: len(x)]


def squash(x, amount=0.7):
    """Three-band upward and downward compression, the over-compressed sheen on modern synths."""
    lo = butter_filter(x, "lowpass", 220, 2)
    hi = butter_filter(x, "highpass", 2800, 2)
    out = np.zeros_like(x)
    for band, target in ((lo, .16), (x - lo - hi, .2), (hi, .13)):
        e = np.sqrt(butter_filter(np.mean(band ** 2, axis=1), "lowpass", 18, 1).clip(1e-10))
        ref = np.percentile(e, 95) + 1e-9
        gain = (target / np.maximum(e / ref * target, target * 0.06)) ** 0.75
        out += band / ref * target * np.minimum(gain, 6)[:, None]
    return x * (1 - amount) + out * amount


def squelch(x, step, rng):
    """High-resonance sweep, rhythmic phaser, spectral gate, squash, distortion. In that order."""
    y = resonant_wobble(x, rng.uniform(13, 27), rng.uniform(260, 420), rng.uniform(2600, 5200), 0.86, rng)
    y = phaser(y, step * float(rng.choice([4, 6, 8])))
    y = spectral_gate(y, rng.uniform(0.18, 0.32))
    return distort(squash(y, 0.8), 14, "tanh")


def pattern_gate(x, step, slots, on):
    """Volume shaper: `slots` steps per slice, looping over the `on` pattern."""
    pos = (np.arange(len(x)) / SR / (step * slots)).astype(int) % len(on)
    g = butter_filter(np.asarray(on, float)[pos], "lowpass", 90, 1)
    return x * g[:, None]


def triplets(x, step, bars):
    """Replays the first three quarters of each bar's grid squeezed into dotted time, so 3 rolls over the drums' 4."""
    w = int(step * 3 * SR)
    out = np.zeros_like(x)
    fade = np.minimum(1, np.minimum(np.arange(w), np.arange(w)[::-1]) / (0.003 * SR))[:, None]
    for b in range(bars):
        base = int(b * 16 * step * SR)
        for k in range(5):
            src, dst = base + int((k % 4) * 2 * step * SR), base + k * w
            n = min(w, len(x) - src, len(out) - dst)
            if n > 0:
                out[dst: dst + n] += x[src: src + n] * fade[:n]
    return out


def tape_stop(mix, a, b):
    m = b - a
    pos = a + m * (1 - (1 - np.linspace(0, 1, m)) ** 2) * 0.5
    i = pos.astype(int)
    f = (pos - i)[:, None]
    mix[a:b] = (mix[i] * (1 - f) + mix[i + 1] * f) * np.linspace(1, 0, m)[:, None] ** 0.5
