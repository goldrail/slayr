"""The sound set: synth layers, 808, drums and ear candy. All made from scratch."""
import numpy as np
from .dsp import (SR, add, bitcrush, butter_filter, distort, env, highpass, lowpass,
                  midi_hz, saw, sine, supersaw)


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def punch_chord(note, dur, rng, p):
    """Short, bright supersaw stab: the attack layer."""
    n = int((dur + 0.25) * SR)
    f = np.full(n, midi_hz(note))
    x = supersaw(f, rng, 7, p["detune"])
    e = env(n, 0.003, 0.28, 0.45, 0.07, dur)
    cut = 700 + p["bright"] * np.exp(-_t(n / SR)[:n] * 7) + p["bright"] * 0.45
    return lowpass(x, cut, 0.2) * e[:, None]


def pad(note, dur, rng, p):
    """Wide, slower layer behind the chords."""
    n = int((dur + 0.6) * SR)
    t = np.arange(n) / SR
    f = midi_hz(note) * 2 ** (0.05 * np.sin(2 * np.pi * 4.3 * t + rng.random() * 6) / 12)
    x = supersaw(f, rng, 5, p["detune"] * 1.4)
    return lowpass(x, 1500 + 700 * np.sin(2 * np.pi * 0.2 * t), 0.05) * env(n, 0.09, 1, 0.8, 0.25, dur)[:, None]


def bell(note, dur, rng, p):
    """FM bell for sparkle. Inharmonic ratio keeps it glassy, not chiptune."""
    n = int(1.3 * SR)
    t = np.arange(n) / SR
    hz = midi_hz(note)
    mod = np.sin(2 * np.pi * hz * 3.51 * t) * 2.2 * np.exp(-t * 9)
    x = np.sin(2 * np.pi * hz * t + mod) * np.exp(-t * 4.5)
    x += 0.35 * np.sin(2 * np.pi * hz * 2.005 * t) * np.exp(-t * 7)
    return x * np.minimum(1, t / 0.002)


def lead(notes, total, rng, p):
    """Mono gliding supersaw lead. notes = [(start_s, dur_s, midi)]."""
    n = int(total * SR)
    pitch, gate = np.zeros(n), np.zeros(n)
    cur = notes[0][2] if notes else 69
    pitch[:] = cur
    for s, d, m in notes:
        a, b = int(s * SR), min(n, int((s + d) * SR))
        pitch[a:] = m
        gate[a:b] = 1
    k = 1 - np.exp(-1 / (p["glide"] * SR))
    from scipy.signal import lfilter
    pitch = lfilter([k], [1, k - 1], pitch - pitch[0]) + pitch[0]
    gate = lfilter([0.004], [1, -0.996], gate)
    t = np.arange(n) / SR
    pitch = pitch + 0.16 * np.sin(2 * np.pi * 5.6 * t)
    f = midi_hz(pitch)
    x = supersaw(f, rng, 7, p["detune"] * 1.2, 0.8)
    x += 0.45 * supersaw(f * 2, rng, 5, p["detune"], 1.0)
    return lowpass(x, p["bright"] * 1.5 + 1500, 0.15) * gate[:, None]


def bass808(notes, total, p):
    """Mono 808 line with slides. notes = [(start_s, dur_s, midi, slide_to or None)].

    Three layers. The sub is what headphones feel. The body is the same note driven until it grows overtones, which is
    what a laptop or phone can actually play. The knock is the hit at the front that makes it read as a drum.
    """
    n = int(total * SR)
    f, amp, bite, knock = np.full(n, 50.0), np.zeros(n), np.zeros(n), np.zeros(n)
    for s, d, m, slide in notes:
        a, b = int(s * SR), min(n, int((s + d) * SR))
        if b <= a:
            continue
        t = np.arange(b - a) / SR
        semis = np.full(b - a, float(m))
        if slide is not None:
            semis += (slide - m) * np.clip((t - d * 0.5) / 0.09, 0, 1)
        semis += 20 * np.exp(-t * 90) + 4 * np.exp(-t * 22)              # falls into the note instead of starting on it
        f[a:b] = midi_hz(semis)
        fade = np.clip((d - t) / 0.02, 0, 1)
        amp[a:b] = np.minimum(1, t / 0.001) * np.exp(-t / p["bass_tail"]) * fade
        bite[a:b] = np.exp(-t * 9)
        knock[a:b] = np.sin(2 * np.pi * np.cumsum(95 + 420 * np.exp(-t * 60)) / SR) * np.exp(-t * 32) * fade
    tone = sine(f) * amp
    sub = butter_filter(np.tanh(1.6 * tone), "lowpass", 110)
    push = 10 ** (p["bass_drive"] / 20)
    body = np.tanh(push * tone + 0.35 * amp) - np.tanh(0.35 * amp)       # lopsided on purpose: even and odd overtones
    body = distort(body + 0.12 * saw(f) * amp, p["bass_drive"] * 0.6, "hard")
    body = lowpass(highpass(body, 85), p["bass_top"] * (0.7 + 2.2 * bite), 0.12)
    return np.tanh(1.1 * (sub + 0.8 * body + 0.7 * knock))


def dirty808(notes, total, p):
    """Vandal's 808: the same line folded and clipped until it growls."""
    n = int(total * SR)
    f, amp = np.full(n, 50.0), np.zeros(n)
    for s, d, m, slide in notes:
        a, b = int(s * SR), min(n, int((s + d) * SR))
        if b <= a:
            continue
        t = np.arange(b - a) / SR
        semis = np.full(b - a, float(m))
        if slide is not None:
            semis += (slide - m) * np.clip((t - d * 0.55) / 0.07, 0, 1)
        semis += 22 * np.exp(-t * 55)                       # pitch knock at the front
        f[a:b] = midi_hz(semis)
        fade = np.clip((d - t) / 0.012, 0, 1)
        amp[a:b] = np.minimum(1, t / 0.002) * np.exp(-t / p["bass_tail"]) * fade
    tone = sine(f) * amp
    sub = butter_filter(distort(tone, 8), "lowpass", 100)        # solid, mono, always there
    grit = distort(tone + 0.25 * lowpass(saw(f), 1400) * amp, p["bass_drive"], "tanh")
    grit = distort(grit + 0.3 * distort(tone, 14, "fold") * amp, p["bass_drive"] * 0.5, "hard")
    grit = lowpass(highpass(grit, 90), p["bass_top"], 0.1)
    growl = butter_filter(grit, "bandpass", [180, 900], 1)       # what laptop speakers can play
    return distort(sub * 1.1 + grit * 0.75 + growl * 0.6, 7, "hard")


def impact(rng, p):
    """Sub boom plus noise burst for the first beat of a drop."""
    t = _t(1.6)
    x = sine(32 + 110 * np.exp(-t * 7)) * np.exp(-t * 2.4)
    return distort(x, 14) + highpass(_noise(rng, 1.6), 900) * np.exp(-t * 7) * 0.3


def kick(p):
    t = _t(0.28)
    x = sine(48 + 190 * np.exp(-t * 38)) * np.exp(-t * 13)
    x += 0.25 * np.exp(-t * 420) * np.sign(np.sin(2 * np.pi * 1900 * t))
    return distort(x, 9)


def _noise(rng, sec):
    return rng.standard_normal(int(sec * SR))


def clap(rng, p):
    t = _t(0.32)
    e = sum(np.where(t >= o, np.exp(-(t - o) * 190), 0) for o in (0, 0.009, 0.019))
    e = e + np.where(t >= 0.028, np.exp(-(t - 0.028) * 19), 0) * 0.8
    x = _noise(rng, 0.32) * e
    x = butter_filter(x, "bandpass", [850, 6500], 1)
    return distort(x, 10)


def snare(rng, p, tone=195):
    t = _t(0.26)
    body = sine(tone + 120 * np.exp(-t * 60)) * np.exp(-t * 24)
    nz = highpass(_noise(rng, 0.26), 1800) * np.exp(-t * 20)
    return distort(body * 0.8 + nz * 0.55, 8)


def hat(rng, p, open_=False):
    sec, k = (0.34, 9) if open_ else (0.07, 75)
    t = _t(sec)
    metal = sum(np.sign(np.sin(2 * np.pi * f * t + rng.random() * 6))
                for f in (3117, 4211, 5433, 6271, 7919, 8803)) / 6
    x = highpass(metal * 0.7 + _noise(rng, sec) * 0.45, 7000, 4)
    return x * np.exp(-t * k)


def crash(rng, p):
    t = _t(1.8)
    return highpass(_noise(rng, 1.8), 4500) * np.exp(-t * 2.6)


def glass(rng, p):
    """Glass break used to mark section starts."""
    out = highpass(_noise(rng, 0.7), 3500) * np.exp(-_t(0.7) * 16) * 0.8
    for _ in range(26):
        s = int(rng.uniform(0, 0.35) * SR)
        t = np.arange(len(out) - s) / SR
        out[s:] += np.sin(2 * np.pi * rng.uniform(2500, 9500) * t) * np.exp(-t * rng.uniform(18, 60)) * 0.22
    return out


def _formant(src, formants):
    return sum(g * butter_filter(src, "bandpass", [f * 0.88, f * 1.13], 2) for f, g in formants)


VOWELS = {"ey": [(530, 1), (1850, .7), (2500, .4)], "ah": [(750, 1), (1200, .7), (2600, .3)],
          "oh": [(480, 1), (850, .6), (2500, .2)]}


def chant(rng, p, vowel="ey"):
    """A small crowd shouting one syllable."""
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for _ in range(7):
        f = rng.uniform(120, 215) * (1 + 0.18 * np.exp(-t * 14) - 0.25 * t)
        v = _formant(saw(f, rng.random()) + 0.15 * rng.standard_normal(n), VOWELS[vowel])
        add(out, v * np.minimum(1, t / 0.012) * np.exp(-t * 9), rng.integers(0, 700), rng.uniform(.6, 1))
    return distort(out, 9)


def vocal_chop(note, dur, rng, p):
    """Pitched, formant-filtered 'voice' note."""
    n = int((dur + 0.08) * SR)
    t = np.arange(n) / SR
    f = midi_hz(note) * 2 ** ((0.25 * np.sin(2 * np.pi * 6 * t) - 1.5 * np.exp(-t * 40)) / 12)
    x = _formant(saw(f) + saw(f * 1.006, .3), VOWELS[str(rng.choice(["ah", "ey"]))])
    return x * env(n, 0.008, 0.3, 0.6, 0.04, dur)


def riser(sec, rng):
    n = int(sec * SR)
    t = np.linspace(0, 1, n)
    x = lowpass(rng.standard_normal(n), 400 + 9000 * t ** 2, 0.6)
    return x * t ** 2


def crushed(x, p):
    return x if p["crush"] < 0.05 else x * (1 - p["crush"]) + bitcrush(x, 7, 5) * p["crush"]


def to_pan(x, pan):
    a = (pan + 1) * np.pi / 4
    return np.column_stack([x * np.cos(a), x * np.sin(a)]) * np.sqrt(2)
