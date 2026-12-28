"""Turns notes into audio: layers, buses, FL-style effects, arrangement, master."""
import numpy as np
from . import instruments as ins
from .compose import compose
from .sampler import flip_bar, record
from .studio import drum
from .voices import VOICES
from .dsp import (SR, add, butter_filter, clip_master, delay, distort, highpass, level,
                  lowpass, midi_hz, reverb, ringmod, saw, shelf, widen)


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def duck(n, times, depth, release):
    """Sidechain curve: dips at each hit."""
    g = np.ones(n)
    m = int(release * SR)
    shape = 1 - depth * np.exp(-np.arange(m) / m * 4)
    for t in times:
        a = int(t * SR)
        b = min(n, a + m)
        if a < n:
            g[a:b] = np.minimum(g[a:b], shape[: b - a])
    return g[:, None]


# bus: (level, distortion dB, low cut Hz, pan). Each layer gets its own space so a tall stack stays readable.
# The hook (lead) is the loudest synth part on purpose.
MIX = {
    "chords": (.52, None, 200, 0), "chords2": (.36, None, 280, 0), "sub_chords": (.24, None, 120, 0),
    "pad": ("pad_level", 3, 300, 0), "swell": (.26, 4, 500, .35), "lead": ("lead_level", None, 300, 0),
    "octave": (.28, 6, 900, -.25), "harmony": (.36, 4, 450, .45), "counter": (.42, 6, 350, -.5),
    "arp_l": ("bell_level", 5, 600, -.85), "arp_r": ("bell_level", 5, 700, .85), "runs": (.32, 5, 900, .3),
    "vox": ("chop_level", 8, 350, 0), "perc": (.36, 8, 70, .4), "solo": (.62, 2, 90, 0), "solo2": (.45, 2, 300, .15),
    "guitar": (.8, 0, 90, 0), "growl": (.8, 6, 110, 0),
}


def pan_bus(x, pan):
    """Balance control that keeps a stereo sound's width."""
    return x * [min(1, 1 - pan), min(1, 1 + pan)] if pan else x


def tape_stop(mix, a, b):
    """The beat slows down to nothing, like someone put a hand on the record."""
    m = b - a
    pos = a + m * (1 - (1 - np.linspace(0, 1, m)) ** 2) * 0.5
    i = pos.astype(int)
    f = (pos - i)[:, None]
    mix[a:b] = (mix[i] * (1 - f) + mix[i + 1] * f) * np.linspace(1, 0, m)[:, None] ** 0.5


def render(p, recipe, seed):
    rng = np.random.default_rng(seed)
    song = compose(p, recipe, rng)
    step = 60 / p["bpm"] / 4
    total = song.bars * 16 * step + 1.5
    n = int(total * SR)
    at = lambda s: int(s * step * SR)
    synth = np.zeros((n, 2))
    hook = np.zeros((n, 2))
    voices = np.zeros((n, 2))                         # chops stay audible through the holes

    by_bus = {}
    for note in song.notes:
        by_bus.setdefault(note[0], []).append(note)
    if song.glide:
        by_bus.setdefault("lead", [])
    gate_pos = (np.arange(n) / SR / step) % 4
    gate = np.where((gate_pos < 1) | ((gate_pos >= 2) & (gate_pos < 3)), 1.0, 1 - p["gate"])
    gate = butter_filter(gate, "lowpass", 60, 1)[:, None]

    for bus, notes in by_bus.items():                 # one layer at a time keeps memory low
        vol, drive, low_cut, pan = MIX[bus]
        vol = p[vol] if isinstance(vol, str) else vol
        buf, cache = np.zeros((n, 2)), {}
        loose = 0.0 if bus in ("chords", "sub_chords", "growl") else 0.007
        for k, (_, voice, s, ln, chord) in enumerate(notes):
            key = (voice, tuple(chord), ln, k % 3)
            if key not in cache:
                x = sum(VOICES[voice](m, ln * step * 0.94, rng, p) for m in chord)
                cache[key] = x / (np.sqrt(np.mean(x[: SR // 4] ** 2)) + 1e-9)
            feel = (1.0 if s % 4 == 0 else 0.84) * rng.uniform(0.9, 1.08)
            add(buf, cache[key], max(0, at(s) + int(rng.normal(0, loose) * SR)), feel)
        if bus == "lead" and song.glide:
            g = ins.lead([(s * step, ln * step * 0.97, m) for s, ln, m in song.glide], total, rng, p)[:n]
            buf[: len(g)] += level(g, 1.0)
        if bus == "pad":
            buf *= gate
        buf = level(distort(norm(buf), p["synth_drive"] if drive is None else drive, "tanh", 0.85), vol)
        buf = pan_bus(highpass(buf, low_cut), pan)
        if bus in ("lead", "vox", "harmony", "solo2"):
            buf = delay(buf, step * 3, 0.4, 0.28)
        if bus in ("lead", "solo2"):
            hook += buf
        elif bus == "vox":
            voices = buf
        else:
            synth += buf

    # each world gets its own recorded-and-flipped sample
    sample = np.zeros((n, 2))
    records = {}
    for name in {x[0] for x in song.sample}:
        w = song.worlds[name]
        tune = [(b * 16 + s, ln, w.note(d)) for b in range(4) for s, ln, d in w.leads[b]]
        records[name] = record(w.chords, tune, p["bpm"], p["sample_up"], w.voices["ensemble"], rng, p)
    for name, bar, b, chopped in song.sample:
        rec = records[name]
        x = flip_bar(rec, b, step, p["flip"]) * 0.75 if chopped else rec[at(b * 16): at((b + 1) * 16)]
        add(sample, x, at(bar * 16))
    synth += level(sample, p["sample_level"])

    for s, ln in song.holes:                          # everything ducks out except 808 and voices
        synth[at(s): at(s + ln)] *= 0.04
        hook[at(s): at(s + ln)] *= 0.04
    loud = np.sqrt(butter_filter(np.mean(hook ** 2, axis=1), "lowpass", 6, 1).clip(0))
    synth *= (1 - 0.42 * np.clip(loud / (np.percentile(loud, 90) + 1e-9), 0, 1))[:, None]
    synth += voices + shelf(hook, 2500, 1)
    synth = ins.crushed(synth / 4, p)
    synth = reverb(synth, rng, 1.5, p["space"])
    synth = widen(shelf(highpass(synth, 190), 5000, 4), 0.9)

    # synths move out of the way of the kick, and pump hard in EDM drops
    kicks = [s for s, name, _ in song.hits if name == "kick"]
    is_edm = lambda s: any(f * 16 <= s < (f + b) * 16 for f, b in song.edm)
    synth *= duck(n, [s * step for s in kicks if not is_edm(s)], 0.5, 0.15)
    synth *= duck(n, [s * step for s in kicks if is_edm(s)], 0.92, step * 3.6)
    synth *= duck(n, [s * step for s, _, _, _ in song.bass], 0.3, 0.2)

    a = at(song.sections[0][3] * 16)                  # intro opens up from a muffled radio
    synth[:a] = lowpass(synth[:a], np.geomspace(700, 9000, a), 0.2)

    synth = level(synth, 0.2 * p["synth_level"])
    for first, bars in song.builds:                   # lows drain out, noise and pitch climb
        a, b = at(first * 16), at((first + bars) * 16)
        ramp = np.linspace(0, 1, b - a)[:, None]
        synth[a:b] = synth[a:b] * (1 - ramp) + highpass(synth[a:b], 900) * ramp * 0.9
        add(synth, ins.riser((b - a) / SR, rng), a, 0.07)
        t = np.arange(b - a) / SR
        climb = saw(midi_hz(48 + 24 * (t / t[-1]) ** 1.5)) * (t / t[-1]) ** 2
        add(synth, lowpass(climb, 3500), a, 0.03)

    kit = {
        "kick": [ins.kick(p)], "clap": [ins.clap(rng, p)],
        "snare": [ins.snare(rng, p), ins.snare(rng, p, 215)],
        "hat": [ins.hat(rng, p) for _ in range(3)], "open": [ins.hat(rng, p, True)],
        "crash": [ins.crash(rng, p)], "glass": [ins.glass(rng, p)], "chant": [ins.chant(rng, p, "ey")],
        "impact": [ins.impact(rng, p)], "reverse": [ins.crash(rng, p)[: at(8)][::-1]],
    }
    for name, real, body in (("snare", "snare", .45), ("clap", "clap", .5), ("hat", "hat", .25), ("open", "open", .2),
                             ("crash", "crash", .15), ("kick", "kick", 1.3)):
        takes = drum(real)                            # recorded hit on top, coded hit underneath for weight
        if takes:
            under = kit[name]
            kit[name] = []
            for k, take in enumerate(takes):
                low = ins.to_pan(norm(under[k % len(under)]), 0) if under[k % len(under)].ndim == 1 else norm(under[k % len(under)])
                x = np.zeros((max(len(take), len(low)), 2))
                x[: len(take)] += norm(distort(take, 6)) * (.5 if name == "kick" else 1)
                x[: len(low)] += low * body
                kit[name].append(x)
    loud = {"kick": 1.0, "clap": .72, "snare": .55, "hat": .5, "open": .5, "crash": .34, "glass": .4,
            "chant": .42, "impact": 1.0, "reverse": .3}
    drums = np.zeros((n, 2))
    for k, (s, name, v) in enumerate(song.hits):
        snd = norm(kit[name][int(rng.integers(len(kit[name])))])
        if name == "hat":
            pan = 0.25 if k % 2 else -0.15
            snd = pan_bus(snd, pan) if snd.ndim == 2 else ins.to_pan(snd, pan)
        add(drums, snd, at(s), loud[name] * v)
    for s, ln in song.holes:
        drums[at(s): at(s + ln)] *= 0.15
    drums = distort(ringmod(drums, 42, p["ring"]), p["drum_drive"], "hard", 0.7)
    drums = norm(drums) * p["drum_level"]

    line = [(s * step, ln * step, m, sl) for s, ln, m, sl in song.bass]
    warm = ins.bass808(line, total, dict(p, bass_drive=p["bass_drive"] * 0.35, bass_top=1300))[:n]
    hard = ins.bass808(line, total, p)[:n]
    dirt, drop_no = np.zeros(n), 0
    for kind, _, first, bars in song.sections:
        drop_no += kind == "drop"
        lo, hi = {"drop": (.25 * drop_no, .3 + .3 * drop_no), "verse": (0, .3), "strip": (.5, .9), "fake": (.3, .3),
                  "edm": (.2, .5), "dnb": (.3, .7), "metal": (.4, .8), "dubstep": (.4, .8)}.get(kind, (0, 0))
        dirt[at(first * 16): at((first + bars) * 16)] = np.linspace(min(1, lo), min(1, hi), at((first + bars) * 16) - at(first * 16))
    dirt = np.clip(butter_filter(dirt, "lowpass", 20, 1), 0, 1)
    bass = warm / warm.std() * (1 - dirt) + hard / hard.std() * dirt
    bass = bass[:, None] * duck(n, [s * step for s in kicks], 0.4, 0.035)

    mix = synth + drums * 0.72 + level(np.repeat(bass, 2, axis=1), 0.2 * p["bass_level"])

    for s, ln, sl in song.stutters:                   # beat repeat
        a, w = at(s), at(sl)
        for k in range(1, int(ln / sl)):
            mix[a + k * w: a + (k + 1) * w] = mix[a: a + w]
    for s, ln in song.tape:
        tape_stop(mix, at(s), at(s + ln))
    for s, ln in song.drops:                          # dead air, with only the shout poking through
        a, b = at(s), at(s + ln)
        shout = norm(kit["chant"][0])
        mix[a:b] *= np.exp(-np.arange(b - a) / (0.012 * SR))[:, None]
        add(mix, shout[: at(1.8)], at(s + ln - 2), 0.3)

    mix = shelf(mix, 7000, 2.5)
    out, pushed = clip_master(mix, p["loudness"])
    tail = int(2.5 * SR)
    out[-tail:] *= np.linspace(1, 0, tail)[:, None]
    return out, song, {"synth": synth, "drums": drums, "bass": bass, "clip_db": pushed}
