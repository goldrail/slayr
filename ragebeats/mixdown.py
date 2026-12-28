"""Renders a Beat: plays every pattern on its synth, applies effects, lays out the playlist, mixes."""
import numpy as np
from . import fx, instruments as ins, surge
from .dsp import (SR, add, bitcrush, butter_filter, clip_master, delay, distort, highpass, level, lowpass,
                  reverb, ringmod, shelf)
from .recipes import FINISHES
from .recorded import guitar, guitar_lead, instrument
from .sounds import choose
from .studio import drum

BASS_LEVEL = 0.2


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
    down, live = p["drum_pitch"], FINISHES[p["finish"]]["live"]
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


def palm_muted(m, d, rng, p):
    y = guitar(m, d, rng, p)
    return lowpass(y, 1500) * np.exp(-np.arange(len(y)) / SR * 16)[:, None] if d < .15 else y


VOICES = {"GUITAR": palm_muted, "GUITAR_LEAD": guitar_lead, "PIANO": instrument("piano"), "CHOP": ins.vocal_chop}


def play_part(part, preset, notes, key, step, bars, rng, p):
    """One scene of one part with its effects, plus a tail."""
    total = bars * 16 * step + 1.2
    if part["role"] in VOICES:
        x = np.zeros((int(total * SR), 2))
        for s, ln, m in notes:
            y = stereo(VOICES[part["role"]](m + key, max(.05, ln * step * .96), rng, p))
            add(x, y, int(s * step * SR), .8 + .2 * (round(s) % 4 == 0))
    else:
        x = surge.play(preset, [(s * step, max(.04, ln * step * .96), m + key, 118 if round(s) % 4 == 0 else 98) for s, ln, m in notes], total)
    x = norm(x)
    if part["drive"]:
        x = distort(x, max(1.5, part["drive"] * FINISHES[p["finish"]]["synth"]), "tanh")
    for f in part["fx"]:
        if f == "squelch":
            x = fx.squelch(x, step, rng)
        elif f == "squash":
            x = fx.squash(x, .65)
        elif f == "growl":
            x = distort(fx.resonant_wobble(x, 1 / (step * p["wobble"]), 160, 3200, .8, rng), 12, "tanh")
        elif f == "phaser":
            x = fx.phaser(x, step * 32)
        elif f == "gate":
            x = fx.pattern_gate(x, step, 1, [1, .35, 1, .35])
        elif f == "gate2":
            x = fx.pattern_gate(x, step, 1, [[1, 1, 0, 1, 1, 0, 1, 0], [1, 0, 1, 1, 0, 1, 1, 0], [1, 1, 1, 0]][p["gate_shape"]])
        elif f == "delay":
            x = delay(x, step * 3, .38, .25)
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


def render(beat, p, seed):
    rng = np.random.default_rng(seed)
    look = FINISHES[p["finish"]]
    p = {**p, **{k: .75 * v + .25 * p[k] for k, v in look["set"].items()}}     # the finish leads, learned settings colour it
    step = 60 / beat.bpm / 4
    at = lambda s: int(s * step * SR)
    n = at(beat.steps) + int(1.5 * SR)
    music, low, drums, extras = (np.zeros((n, 2)) for _ in range(4))
    kit = drum_kit(p, rng)
    line, kick_times = [], []
    for sc in beat.scenes:
        t0, key, length = sc["start"] * 16, sc["key"], sc["bars"] * 16
        here = np.zeros((at(length) + int(1.2 * SR), 2))
        for name, notes in sc["notes"].items():
            add(here, play_part(beat.parts[name], p["presets"].get(name), notes, key, step, sc["bars"], rng, p), 0)
        if sc["kind"] == "rise":
            here = lowpass(here, np.geomspace(500, 12000, len(here)), .3)
        add(music, here, at(t0))
        line += [((t0 + s) * step, ln * step, m + key, sl + key if sl is not None else None) for s, ln, m, sl in sc["bass"]]
        for s, name, v in sc["drums"]:
            hits = kit[name]
            x = hits[int(rng.integers(len(hits)))]
            if name == "hat":
                x = pitch_hit(x, [0, 1.5, 0, -1.5][int(s * 2) % 4])          # subtle up-down hats
            add(drums, norm(x), at(t0 + s), v * LOUD[name])
            if "kick" in name:
                kick_times.append((t0 + s) * step)
        if sc["enter"]:
            add(extras, ins.impact(rng, p), at(t0), .3)
            add(extras, norm(ins.crash(rng, p)), at(t0), .1)
        if sc["exit"] == "scream":
            y = scream(min(16, length / 2) * step, rng)
            add(extras, y, at(t0 + length) - len(y), .12)
    line.sort()

    # 808: one line for the whole song so slides and tails stay natural
    bass = ins.bass808(line, n / SR, p)[:n]
    bass = np.pad(bass, (0, n - len(bass)))
    dip = np.ones(n)
    for t in kick_times:
        a = int(t * SR)
        m = min(int(.05 * SR), n - a)
        dip[a: a + m] = np.minimum(dip[a: a + m], np.linspace(.35, 1, m))
    low[:] = level(stereo(bass * dip), BASS_LEVEL * p["bass_level"])

    pump = np.ones(n)                                                     # music leans back on every kick
    for t in kick_times:
        a, m = int(t * SR), int(.14 * SR)
        m = min(m, n - a)
        pump[a: a + m] = np.minimum(pump[a: a + m], np.linspace(1 - p["pump"], 1, m))
    if look["fry"]:
        music = music * (1 - look["fry"]) + level(bitcrush(norm(distort(music, 20, "hard")), 6, 3), np.sqrt(np.mean(music ** 2)) + 1e-9) * look["fry"]
    music = lowpass(music, look["dark"], .1)
    mid = music.mean(axis=1, keepdims=True)
    music = mid + (music - mid) * look["width"]
    music = level(reverb(music, rng, 1.1, p["space"]), .19 * p["synth_level"]) * pump[:, None]
    drums = norm(distort(ringmod(drums, 41, p["ring"]), p["drum_drive"], "hard", .75)) * .74 * p["drum_level"]
    mix = music + low + drums + extras

    for sc in beat.scenes:
        end = (sc["start"] + sc["bars"]) * 16
        if sc["exit"] == "stutter":
            a, w = at(end - 4), at(1)
            for k in range(1, 4):
                mix[a + k * w: a + (k + 1) * w] = mix[a: a + w]
        elif sc["exit"] == "tape":
            fx.tape_stop(mix, at(end - 4), at(end))
        elif sc["exit"] in ("hush", "scream"):
            a, b = at(end - (4 if sc["exit"] == "hush" else 2)), at(end)
            mix[a:b] = mix[a:b] * np.exp(-np.arange(b - a) / (.015 * SR))[:, None] + extras[a:b] * .8
    if beat.scenes[-1]["exit"] in ("tape", "cut"):
        mix[at(beat.steps):] = 0
    mix[-int(.4 * SR):] *= np.linspace(1, 0, int(.4 * SR))[:, None]
    if beat.tune:
        mix = shift(mix, beat.tune)
    out, pushed = clip_master(shelf(mix, 7500, look["air"]), p["loudness"])
    return out, pushed
