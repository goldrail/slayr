"""Different instruments, so beats and sections don't all share one synth.
Every voice is fn(note, dur, rng, p) -> mono or stereo audio."""
import numpy as np
from numba import njit
from .dsp import (SR, bitcrush, butter_filter, distort, env, highpass, lowpass,
                  midi_hz, saw, sine, supersaw)
from .recorded import RECORDED
from .studio import PLAYERS
from .instruments import _formant, bell, pad, punch_chord, vocal_chop


def _span(dur, tail):
    n = int((dur + tail) * SR)
    return n, np.arange(n) / SR


@njit(cache=True)
def _string(noise, n, period, damp, keep):
    """Plucked string: a burst of noise circulating in a tuned, damped loop."""
    size = int(period) + 2
    buf = np.zeros(size)
    buf[: len(noise)] = noise[: size]
    out = np.zeros(n)
    last, frac, whole = 0.0, period - int(period), int(period)
    w = whole
    for i in range(n):
        a, b = buf[(w - whole) % size], buf[(w - whole - 1) % size]
        x = a * (1 - frac) + b * frac
        last = x * (1 - damp) + last * damp
        out[i] = x
        buf[w % size] = last * keep
        w += 1
    return out


def _pluck(note, n, rng, damp, keep):
    hz = midi_hz(note)
    period = SR / hz - damp / (1 - damp)           # the damping filter adds delay
    burst = rng.uniform(-1, 1, int(period))
    return _string(burst - burst.mean(), n, period, damp, keep)


def guitar(note, dur, rng, p):
    """Double-tracked high-gain guitar: root, fifth and octave through an amp and cab."""
    n, _ = _span(dur, 0.06)
    sides = []
    for _ in range(2):
        x = sum(_pluck(note + k + rng.normal(0, 0.03), n, rng, 0.25, 0.9985) for k in (0, 7, 12))
        x = distort(highpass(x, 110), 34, "tanh")
        x = distort(x, 8, "hard")
        x = lowpass(highpass(x, 90), 4800, 0.1)
        sides.append(x + 0.6 * butter_filter(x, "bandpass", [1600, 3200], 1))
    return np.column_stack(sides) * env(n, 0.001, 1, 1, 0.02, dur)[:, None]


def harp(note, dur, rng, p):
    n, _ = _span(1.4, 0)
    return _pluck(note, n, rng, 0.35, 0.997)


def piano(note, dur, rng, p):
    n, t = _span(dur, 0.5)
    hz = midi_hz(note)
    x = np.zeros(n)
    for k in range(1, 15):
        f = hz * k * np.sqrt(1 + 0.0004 * k * k)
        if f > 12000:
            break
        for d in (-0.0004, 0.0005):
            x += np.sin(2 * np.pi * f * (1 + d) * t + rng.random() * 6) * np.exp(-t * (1.2 + 0.55 * k)) / k ** 1.15
    x += butter_filter(rng.standard_normal(n), "bandpass", [300, 2500], 1) * np.exp(-t * 120) * 0.8
    return x * env(n, 0.002, 1, 1, 0.12, dur)


def strings(note, dur, rng, p):
    """Section of bowed players, each with their own vibrato."""
    n, t = _span(dur, 0.35)
    out = np.zeros((n, 2))
    for k in range(6):
        vib = 0.13 * np.sin(2 * np.pi * rng.uniform(4.8, 6.4) * t + rng.random() * 6) * np.minimum(1, t / 0.25)
        x = saw(midi_hz(note + rng.normal(0, 0.06) + vib), rng.random())
        a = (k + 0.5) / 6
        out += np.column_stack([x * np.sqrt(1 - a), x * np.sqrt(a)])
    body = out * 0.5 + butter_filter(out, "bandpass", [420, 900], 1) + 0.8 * butter_filter(out, "bandpass", [2200, 3800], 1)
    return lowpass(body, 6500) * env(n, 0.045, 1, 0.9, 0.12, dur)[:, None]


def choir(note, dur, rng, p):
    n, t = _span(dur, 0.4)
    out = np.zeros((n, 2))
    for k in range(5):
        vib = 0.18 * np.sin(2 * np.pi * rng.uniform(4.5, 6) * t + rng.random() * 6)
        src = saw(midi_hz(note + rng.normal(0, 0.09) + vib), rng.random()) + rng.standard_normal(n) * 0.06
        x = _formant(src, [(700, 1), (1150, .8), (2700, .35), (3400, .2)])
        a = (k + 0.5) / 5
        out += np.column_stack([x * np.sqrt(1 - a), x * np.sqrt(a)])
    return out * env(n, 0.06, 1, 0.95, 0.18, dur)[:, None]


def brass(note, dur, rng, p):
    """Boss-fight fanfare stab."""
    n, t = _span(dur, 0.12)
    f = midi_hz(note - 0.7 * np.exp(-t * 45))
    x = supersaw(f, rng, 5, 0.09, 0.7)
    return distort(lowpass(x, 500 + 5200 * (1 - np.exp(-t * 28)) * np.exp(-t * 2.2), 0.1), 9) * env(n, 0.012, 0.4, 0.75, 0.05, dur)[:, None]


def growl(note, dur, rng, p):
    """Dubstep-style FM growl with a wobbling mouth filter."""
    n, t = _span(dur, 0.04)
    f = midi_hz(note)
    wob = 0.5 - 0.5 * np.cos(2 * np.pi * p["bpm"] / 60 * 2 * t)
    x = np.sin(2 * np.pi * f * t + (1.5 + 5 * wob) * np.sin(2 * np.pi * f * t))
    x = distort(x + 0.5 * saw(np.full(n, f * 1.004)), 20, "fold")
    x = lowpass(x, 500 + 5500 * wob, 0.65) + 0.25 * x
    return x * env(n, 0.002, 1, 1, 0.015, dur)


def hoover(note, dur, rng, p):
    n, t = _span(dur, 0.12)
    f = midi_hz(note - 9 * np.exp(-t * 26) + 0.12 * np.sin(2 * np.pi * 6 * t))
    pwm = saw(f) - saw(f, 0.5 + 0.0)               # pulse wave
    x = supersaw(f, rng, 7, 0.38) + 0.5 * pwm[:, None] + 0.6 * saw(f / 2)[:, None]
    return distort(lowpass(x, p["bright"] * 1.2 + 1200, 0.2), 10) * env(n, 0.004, 1, 0.9, 0.05, dur)[:, None]


def fm_keys(note, dur, rng, p):
    """Glassy digital keys."""
    n, t = _span(dur, 0.35)
    f = midi_hz(note)
    x = np.sin(2 * np.pi * f * t + 1.6 * np.exp(-t * 5) * np.sin(2 * np.pi * f * t))
    x += 0.5 * np.sin(2 * np.pi * f * 2 * t + 1.1 * np.exp(-t * 16) * np.sin(2 * np.pi * f * 14 * t)) * np.exp(-t * 4)
    return distort(x, 7) * env(n, 0.002, 0.7, 0.4, 0.12, dur)


def zap_pluck(note, dur, rng, p):
    """Tight trance pluck; the filter snaps shut."""
    n, t = _span(min(dur, 0.35), 0.15)
    x = supersaw(np.full(n, midi_hz(note)), rng, 7, p["detune"] * 0.8)
    return lowpass(x, 250 + 11000 * np.exp(-t * 24), 0.45) * np.exp(-t * 9)[:, None]


def organ(note, dur, rng, p):
    n, t = _span(dur, 0.05)
    f = midi_hz(note)
    x = sum(g * np.sin(2 * np.pi * f * h * t + 0.4 * np.sin(2 * np.pi * 6.7 * t))
            for h, g in ((0.5, .7), (1, 1), (1.5, .6), (2, .7), (3, .5), (4, .5), (6, .3), (8, .3)))
    return distort(x, 14) * env(n, 0.004, 1, 1, 0.02, dur)


def siren(note, dur, rng, p):
    n, t = _span(dur, 0.05)
    f = midi_hz(note + 2.0 * np.sin(2 * np.pi * 3.2 * t))
    return distort(lowpass(saw(f) + saw(f * 1.01, .4), 5200, 0.4), 16) * env(n, 0.02, 1, 1, 0.03, dur)


VOICES = {f.__name__: f for f in (punch_chord, pad, bell, vocal_chop, guitar, harp, piano, strings, choir,
                                  brass, growl, hoover, fm_keys, zap_pluck, organ, siren)}

# recorded instruments replace the coded versions; without the sound bank, fall back to the nearest coded one
for name, stand_in in {"tremolo": strings, "violin": strings, "pizzicato": harp, "church_organ": organ,
                       "music_box": bell, "orchestra_hit": brass, "e_piano": fm_keys, "flute": siren, "taiko": piano,
                       "guitar_lead": hoover}.items():
    VOICES[name] = stand_in
VOICES.update(RECORDED)
VOICES.update(PLAYERS)                               # best available recording wins
