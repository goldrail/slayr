"""Renders a Beat: plays every pattern on its synth, applies effects, lays out the playlist, mixes."""
import numpy as np
from . import fx, instruments as ins, surge
from .dsp import (SR, add, bitcrush, butter_filter, clip_master, delay, distort, highpass, level, lowpass,
                  reverb, ringmod, shelf)
from .recorded import guitar
from .songs import clips
from .sounds import choose
from .studio import drum

BASS_LEVEL = 0.125


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def stereo(x):
    return x if x.ndim == 2 else np.column_stack([x, x])


def shift(x, cents):
    r = 2 ** (cents / 1200)
    pos = np.arange(int(len(x) / r) - 1) * r
    i = pos.astype(int)
    f = (pos - i)[:, None]
    return x[i] * (1 - f) + x[i + 1] * f


def pitch_hit(x, semis):
    return shift(stereo(x), semis * 100)


def scream(sec, rng):
    """Reversed screams: the riser."""
    n = int(sec * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for k in range(4):
        f = rng.uniform(420, 760) * (1 + .25 * np.exp(-t * 3) + .03 * np.sin(2 * np.pi * rng.uniform(20, 38) * t))
        src = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .5 + rng.standard_normal(n) * .7
        v = sum(g * butter_filter(src, "bandpass", [c * .85, c * 1.15], 2) for c, g in ((950, 1), (1500, .9), (2900, .6)))
        add(out, ins.to_pan(v * np.exp(-t * 2.2 / sec), rng.uniform(-.7, .7)), 0)
    return norm(distort(out, 16))[::-1]


def drum_kit(p, rng):
    """Each beat gets its own kit: own pitches, own snare layers, own dirt."""
    down, live = p["drum_pitch"], p["live"]
    real = {k: drum(k) for k in ("snare", "flam", "hat", "open", "crash", "tom", "kick", "clap")}
    pick = lambda k: real[k][int(rng.integers(len(real[k])))] if real[k] else None

    def stack(*layers):
        layers = [(stereo(x), g) for x, g in layers if x is not None]
        out = np.zeros((max(len(x) for x, _ in layers), 2))
        for x, g in layers:
            out[: len(x)] += norm(x) * g
        return out

    t = np.arange(int(.22 * SR)) / SR
    zap = np.sin(2 * np.pi * np.cumsum(180 + p["snare_zap"] * np.exp(-t * 45)) / SR) * np.exp(-t * 22)
    ring = np.sin(2 * np.pi * p["snare_ring"] * t) * np.exp(-t * 16)
    snare = distort(stack((pitch_hit(pick("flam") if rng.random() < .4 else pick("snare"), down), .2 + live), (ins.snare(rng, p, 185), 1 - .8 * live), (zap, .8 - .7 * live), (ring, .25)), 14, "hard")
    clap = distort(stack((ins.clap(rng, p), 1.1 - .7 * live), (pitch_hit(pick("clap"), down), .2 + .8 * live)), 12, "hard")
    hat = [highpass(distort(stack((ins.hat(rng, p), 1.05 - live), (pitch_hit(h, p["hat_pitch"]), .1 + live)), 8), 6000) for h in real["hat"][:4]]
    kit = {
        "kick": [distort(stack((ins.kick(p), 1.1 - .6 * live), (pick("kick"), live)), 10, "hard")], "snare": [snare], "clap": [clap], "hat": hat,
        "open": [stack((ins.hat(rng, p, True), 1), (pitch_hit(pick("open"), p["hat_pitch"]), .3))[: int(.3 * SR)]],
        "perc": [bitcrush(stack((zap, 1), (ring, .8)), 5, 9)],
        "rkick": [distort(stack((pick("kick"), 1), (ins.kick(p), .8)), 8)], "rsnare": [distort(stack((x, 1)), 9) for x in real["snare"][:4]],
        "rtom": [stack((x, 1)) for x in real["tom"]], "ropen": [stack((x, 1)) for x in real["open"]], "crash": [stack((x, 1)) for x in real["crash"]],
    }
    tom = pitch_hit(pick("tom"), down)
    kit["tom_l"], kit["tom_r"] = [stereo(tom) * [1, .25]], [stereo(pitch_hit(tom, 3)) * [.25, 1]]
    if p["crush"] > .15:
        kit["snare"] = [snare * (1 - p["crush"]) + bitcrush(norm(snare), 6, 4) * p["crush"]]
    return kit


LOUD = {"kick": 1, "clap": .7, "snare": .66, "hat": .36, "open": .36, "perc": .3, "tom_l": .6, "tom_r": .6,
        "rkick": .9, "rsnare": .85, "rtom": .7, "ropen": .3, "crash": .34}


def play_part(part, preset, notes, key, step, rng, p):
    """The 4-bar loop of one part, with its effects and a tail."""
    total = 64 * step + 1.2
    if part["role"] == "GUITAR":
        x = np.zeros((int(total * SR), 2))
        for s, ln, m in notes:
            add(x, guitar(m + key, ln * step, rng, p), int(s * step * SR))
    else:
        x = surge.play(preset, [(s * step, max(.04, ln * step * .96), m + key, 112 if s % 4 == 0 else 100) for s, ln, m in notes], total)
    x = norm(x)
    if part["drive"] > 1:
        x = distort(x, part["drive"], "tanh")
    if "squash" in part["fx"]:
        x = fx.squash(x, .5)
    if "delay" in part["fx"]:
        x = delay(x, step * 3, .3, .18)
    x = highpass(x, part["cut"])
    if part["pan"]:
        x = x * [min(1, 1 - part["pan"]), min(1, 1 + part["pan"])]
    return level(x, part["level"])


def pick_presets(beat, used, rng):
    """A synth preset for every part, avoiding everything in `used`."""
    used, out = list(used), {}
    for name, part in beat.parts.items():
        if not part["role"].isupper():
            out[name] = choose(part["role"], used, rng)
            used.append(out[name])
    return out


def build_drums(bars):
    """Quarters, eighths, then sixteenths, with the open hat joining at the end: the tension before the climax."""
    n, out = bars * 16, []
    for s in range(0, n - 4):
        f = s / n
        gap = 4 if f < .5 else 2 if f < .75 else 1
        if s % gap == 0:
            out += [(s, "snare", .25 + .7 * f), (s, "kick", .3 + .6 * f)] if gap > 1 else [(s, "snare", .25 + .7 * f)]
        if f >= .5 and s % 4 == 0:
            out.append((s, "open", .3 + .5 * f))
    return out


def render(beat, p, seed):
    rng = np.random.default_rng(seed)
    step = 60 / beat.bpm / 4
    at = lambda s: int(round(s * step * SR))
    n = at(beat.steps) + int(1.5 * SR)
    music, drums, extras = (np.zeros((n, 2)) for _ in range(3))
    kit, notes, cache = drum_kit(p, rng), clips(beat.loop), {}
    line, kicks, t0 = [], [], 0
    gain = np.zeros(n)
    for sec in beat.sections:
        size = sec["bars"] * 16
        here = np.zeros((at(size) + int(1.2 * SR), 2))
        for name in sec["parts"]:
            if (name, sec["key"]) not in cache:
                cache[name, sec["key"]] = play_part(beat.parts[name], p["presets"].get(name), notes[name], sec["key"], step, rng, p)
            for s in range(0, size, 64):
                add(here, cache[name, sec["key"]], at(s))
        if sec.get("opens"):
            here = lowpass(here, np.geomspace(500, 14000, len(here)), .15)
        if sec.get("build"):
            here = highpass(lowpass(here, np.geomspace(700, 16000, len(here)), .25), 260)
            hits = build_drums(sec["bars"])
            y = ins.riser((size - 4) * step, rng)
            add(extras, stereo(y), at(t0), .22)
            y = scream(16 * step, rng)
            add(extras, y, at(t0 + size - 4) - len(y), .1)
        else:
            hits = [(s + r, k, v) for r in range(0, size, 64) for s, k, v in beat.loop.drums.get(sec["drums"], [])]
        if sec.get("ends"):
            here *= np.linspace(1, .0, len(here))[:, None] ** .7
        add(music, here, at(t0))
        for r in range(0, size, 64):
            line += [((t0 + r + s) * step, ln * step, m + sec["key"], sl + sec["key"] if sl else None) for s, ln, m, sl in beat.loop.bass.get(sec["bass"], [])]
        for s, name, v in hits:
            x = kit[name][int(rng.integers(len(kit[name])))]
            add(drums, norm(x), at(t0 + s), v * LOUD[name])
            if "kick" in name:
                kicks.append(at(t0 + s))
        if sec.get("hit"):
            add(extras, ins.impact(rng, p), at(t0), .28)
            add(extras, norm(ins.crash(rng, p)), at(t0), .12)
        a, b = at(t0), at(t0 + size)
        gain[a:b] = np.linspace(sec["gain"] * .6, sec["gain"], b - a) if sec.get("build") else sec["gain"]
        gain[b:] = sec["gain"]
        t0 += size

    bass = np.zeros(n)
    y = ins.bass808(line, n / SR, p)[:n]
    bass[: len(y)] = y
    duck, pump = np.ones(n), np.ones(n)
    for a in kicks:
        m = min(int(.05 * SR), n - a)
        duck[a: a + m] = np.minimum(duck[a: a + m], np.linspace(.4, 1, m))
        m = min(int(.12 * SR), n - a)
        pump[a: a + m] = np.minimum(pump[a: a + m], np.linspace(1 - p["pump"], 1, m))
    playing = np.abs(bass) > .01                                          # level it by when it plays, not by the silence around it
    bass *= BASS_LEVEL * p["bass_level"] / (np.sqrt(np.mean(bass[playing] ** 2)) + 1e-9)
    music = level(reverb(music, rng, 1.1, p["space"]), .19 * p["synth_level"]) * pump[:, None]
    drums = norm(distort(drums, p["drum_drive"], "hard", .6)) * .62 * p["drum_level"]
    smooth = butter_filter(gain, "lowpass", 40, 1)[:, None]
    mix = (music + stereo(bass * duck) + drums) * smooth + extras

    t0 = 0
    for sec in beat.sections:                                             # the gap before a drop
        t0 += sec["bars"] * 16
        if sec.get("hush"):
            a, b = at(t0 - sec["hush"]), at(t0)
            mix[a:b] *= np.exp(-np.arange(b - a) / (.02 * SR))[:, None]
    mix[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR))[:, None]
    if beat.tune:
        mix = shift(mix, beat.tune)
    out, pushed = clip_master(shelf(mix, 7500, p["air"]), p["loudness"])
    return out, pushed
