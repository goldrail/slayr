"""Renders a Beat: plays every pattern on its synth, applies effects, lays out the playlist, mixes."""
import numpy as np
from . import fx, instruments as ins, surge
from .dsp import (SR, add, bitcrush, butter_filter, clip_master, delay, distort, highpass, level, lowpass,
                  midi_hz, reverb, ringmod, saw, sine, supersaw)
from .recorded import RECORDED, guitar, guitar_lead
from .songs import clips
from .sounds import choose
from .studio import PLAYERS, drum

BASS_LEVEL = 0.1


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


def pocket(x, depth=.5):
    """Room for a voice: turns down the middle of the stereo image where rapping sits and leaves the sides alone."""
    mid = x.mean(axis=1)
    return x - depth * butter_filter(mid, "bandpass", [500, 3500], 1)[:, None]


def pitch_hit(x, semis):
    return shift(stereo(x), semis * 100)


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
    kit["sn2"] = [bitcrush(norm(pitch_hit(snare, 5)), 6, 5) * [1, .45]]
    kit["sn3"] = [distort(stack((zap, 1), (pitch_hit(pick("snare"), 8), .6)), 10, "hard") * [.45, 1]]
    tom = pitch_hit(pick("tom"), down)
    kit["tom_l"], kit["tom_r"] = [stereo(tom) * [1, .25]], [stereo(pitch_hit(tom, 3)) * [.25, 1]]
    if p["crush"] > .15:
        kit["snare"] = [snare * (1 - p["crush"]) + bitcrush(norm(snare), 6, 4) * p["crush"]]
    return kit


LOUD = {"kick": 1, "clap": .7, "snare": .66, "hat": .36, "open": .36, "perc": .3, "sn2": .4, "sn3": .4, "tom_l": .6, "tom_r": .6,
        "rkick": .9, "rsnare": .85, "rtom": .7, "ropen": .3, "crash": .34}


# How Slayr's released instrumentals spread their energy during a drop, in dB below the total, measured off YouTube ("Sloppy Joe", BloodLuxe and "party").
# Beats Miles scored highest were already the closest to this. The rest were far too bright and harsh.
EDGES = (20, 90, 250, 800, 2500, 7000, 18000)
TONE = (-2.2, -8.0, -9.8, -11.8, -15.5, -16.5)


def balance(x):
    """Energy per band in dB below the total, over the louder half of the audio."""
    m = x.mean(axis=1)
    w = np.blackman(8192)
    hz = np.fft.rfftfreq(8192, 1 / SR)
    e = []
    for i in range(0, len(m) - 8192, SR // 4):
        power = np.abs(np.fft.rfft(m[i: i + 8192] * w)) ** 2
        e.append([power[(hz >= a) & (hz < b)].sum() for a, b in zip(EDGES, EDGES[1:])])
    e = np.array(e)
    e = e[e.sum(axis=1) >= np.median(e.sum(axis=1))].mean(axis=0)
    return 10 * np.log10(e / e.sum() + 1e-12)


def match_tone(x, amount=.85, target=TONE):
    """One smooth EQ curve that moves the mix toward TONE."""
    mids = np.log2([np.sqrt(a * b) for a, b in zip(EDGES, EDGES[1:])])
    curve = np.zeros(6)
    n = len(x)
    hz = np.log2(np.maximum(np.fft.rfftfreq(n, 1 / SR), 10))
    spec = np.fft.rfft(x, axis=0)
    y = x
    for _ in range(3):
        curve = np.clip(curve + amount * (np.array(target) - balance(y)), -12, 12)
        gain = 10 ** (np.interp(hz, mids, curve - curve.mean()) / 20)
        y = np.fft.irfft(spec * gain[:, None], n, axis=0)
    return y


def _voice(make):
    def play(m, dur, rng, p):
        n = int((dur + .12) * SR)
        t = np.arange(n) / SR
        x = make(np.full(n, midi_hz(m)), t, dur, rng)
        return x * (np.minimum(1, t / .003) * np.clip((dur + .1 - t) / .1, 0, 1))[:, None]
    return play


def _saws(f, t, dur, rng):
    """A seven voice saw stack with the filter snapping shut a little, like a stock Serum chord."""
    return lowpass(supersaw(f, rng, 7, .16), 2200 + 5000 * np.exp(-t * 7), .1)


def _digital(f, t, dur, rng):
    """A mono digital lead: saw and pulse, a little vibrato once a note is held, a fast filter bite."""
    f = f * 2 ** (.18 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - .22) / .2, 0, 1) / 12)
    x = saw(f) + .6 * (saw(f * 1.004, .2) - saw(f * 1.004, .55)) + .4 * saw(f / 2, .1)
    return stereo(distort(lowpass(x, 1800 + 6500 * np.exp(-t * 9), .25), 5))


def _osc3(f, t, dur, rng):
    """FL's 3x Osc the way it was set on stream: one saw, two sines."""
    return stereo((.45 * saw(f) + .6 * sine(f) + .4 * sine(f * 2)) * np.exp(-t * 2.5))


def _grit(f, t, dur, rng):
    """M8I's textured bass: a detuned saw pushed hard, then crushed so it crackles."""
    x = distort(saw(f) + saw(f * 1.007, .4) + .6 * saw(f / 2, .2), 18, "hard")
    return stereo(bitcrush(lowpass(x, 900 + 1800 * np.exp(-t * 6), .4), 6, 5))


def texture(x, step, seed):
    """A loop made of the beat itself: cut into 16ths, shuffled, some reversed, crushed and ringing, different in each ear."""
    rng, size = np.random.default_rng(seed), int(step * SR)
    count = int(64 * step * SR) // size
    out = np.zeros((count * size, 2))
    fade = np.minimum(1, np.minimum(np.arange(size), np.arange(size)[::-1]) / 120)
    for c in (0, 1):
        order, flip, on = rng.integers(count, size=16), rng.random(16) < .4, rng.random(16) < .75
        for k in range(count):
            if on[k % 16]:
                cut = x[order[k % 16] * size: (order[k % 16] + 1) * size, c]
                out[k * size: (k + 1) * size, c] = (cut[::-1] if flip[k % 16] else cut) * fade
    out = ringmod(bitcrush(norm(out), 5, 7), float(rng.uniform(300, 1400)), .5)
    return highpass(out, 500)


def _pops(f, t, dur, rng):
    """Like Zenology's Pops Seq: a soft synth that pops open and shuts right away."""
    return lowpass(supersaw(f, rng, 5, .1), 500 + 5200 * np.exp(-t * 26), .12) * np.exp(-t * 7)[:, None]


def _xylo(f, t, dur, rng):
    """Like Serum's Xylo Pluck: a wooden bar, struck."""
    x = sine(f) * np.exp(-t * 9) + .4 * sine(f * 3.93) * np.exp(-t * 28) + .15 * sine(f * 9.2) * np.exp(-t * 60)
    return stereo(distort(x, 4))


def _soft(f, t, dur, rng):
    f = f * 2 ** (.12 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - .2) / .2, 0, 1) / 12)
    return stereo(lowpass(saw(f) + saw(f * 1.005, .3) + sine(f), 1500 + 2500 * np.exp(-t * 6), .1))


def _warm(f, t, dur, rng):
    return lowpass(supersaw(f, rng, 7, .14), 1300 + 500 * np.exp(-t * 2), .05) * np.minimum(1, t / .05)[:, None]


def pinch(m, dur, rng, p):
    """A picked guitar playing the bass notes."""
    from .recorded import _play
    return _play(27, [m], dur, .1) + .5 * _play(28, [m + 12], dur, .1)


def _thumb(f, t, dur, rng):
    """Like Zenology's New Thumb: a plucked synth bass played as a melody."""
    return stereo(distort(lowpass(saw(f) + .7 * sine(f / 2) + .3 * saw(f * 1.003, .5), 500 + 4200 * np.exp(-t * 14), .3) * np.exp(-t * 3), 7))


def _plink(f, t, dur, rng):
    """A short glassy key with a slightly wrong overtone, for riffs that should sound odd."""
    return stereo(distort(sine(f + f * 1.8 * np.exp(-t * 18) * np.sin(2 * np.pi * np.cumsum(f * 1.41) / SR)) * np.exp(-t * 6), 5))


def mute(m, dur, rng, p):
    """Palm-muted guitar chug."""
    from .recorded import _play
    return lowpass(distort(_play(28, [m, m + 7], dur, .04) * np.array([1, 1]), 20, "tanh"), 3800, .1)


REAL = {"THUMB": _voice(_thumb), "PLINK": _voice(_plink), "MUTE": mute, "GUITARLEAD": guitar_lead, "POPS": _voice(_pops), "XYLO": _voice(_xylo), "SOFT": _voice(_soft), "WARM": _voice(_warm), "PINCH": pinch, "GRIT": _voice(_grit), "GUITAR": guitar, "STRINGS": PLAYERS.get("strings"), "PIANO": PLAYERS.get("piano") or RECORDED.get("piano"),
        "EPIANO": RECORDED.get("e_piano"), "SAWS": _voice(_saws), "DIGITAL": _voice(_digital), "OSC3": _voice(_osc3)}


def play_part(part, preset, notes, key, step, rng, p):
    """The 4-bar loop of one part, with its effects and a tail."""
    total = 64 * step + 1.2
    if part["role"] in REAL:
        x = np.zeros((int(total * SR), 2))
        for s, ln, m in notes:
            add(x, REAL[part["role"]](m + key, ln * step, rng, p), int(s * step * SR))
    else:
        x = surge.play(preset, [(s * step, max(.04, ln * step * .96), m + key, 112 if s % 4 == 0 else 100) for s, ln, m in notes], total)
    x = norm(x)
    if part["drive"] > 1:
        x = distort(x, part["drive"], "tanh")
    if "squelch" in part["fx"]:
        x = fx.squelch(x, step, rng)
    if "squash" in part["fx"]:
        x = fx.squash(x, .5)
    if "gate" in part["fx"]:
        x = fx.pattern_gate(x, step, 1, [1, .35, 1, .35])
    if "delay" in part["fx"]:
        x = delay(x, step * 3, .3, .18)
    if "crush" in part["fx"]:
        x = bitcrush(norm(x), 6, 6)
    x = highpass(x, part["cut"])
    if {"twin", "wide"} & set(part["fx"]):                                          # right ear plays the same thing 13 ms late and slightly sharp
        late = np.roll(shift(x, 9)[: len(x)], int(.013 * SR), axis=0)
        late = np.vstack([late, np.zeros((max(0, len(x) - len(late)), 2))])
        near = .4 if "twin" in part["fx"] else 0
        x = np.column_stack([x[:, 0] + near * late[:, 0], late[:, 1] + near * x[:, 1]])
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
    """The roll: quarters, eighths, sixteenths, then 32nds, with toms, claps and an open hat piling on."""
    n, out = bars * 16, []
    s = 0.0
    while s < n - 4:
        f = s / n
        gap = 4 if f < .375 else 2 if f < .625 else 1 if f < .82 else .5
        v = .25 + .75 * f
        out.append((s, "snare", v))
        if gap >= 1:
            out.append((s, "kick", v * .4))
        if f >= .5 and s % 2 == 0:
            out.append((s, "clap", v * .8))
        if f >= .375 and s % 4 == 2:
            out.append((s, "open", v))
        s += gap
    return out


def fill(kind, end, rng):
    """The last half bar of a section."""
    if kind == "roll":
        return [(end - 4 + k * .5, "snare", .4 + .07 * k) for k in range(8)]
    if kind == "triplet":
        return [(end - 4 + k * 4 / 3, "snare", .7 + .1 * k) for k in range(3)]
    return []                                                       # just a hole


def tighten(x, step, size):
    """The end of a buildup: the loop gets cut shorter and shorter, and the last bar climbs in pitch."""
    at = lambda s: int(round(s * step * SR))
    out, src = x.copy(), x.copy()
    fade = int(.004 * SR)

    def paste(a, b, length):
        while a < b - .01:
            cut = src[at(size - 32): at(size - 32) + at(length)].copy()
            cut[:fade] *= np.linspace(0, 1, fade)[:, None]
            cut[-fade:] *= np.linspace(1, 0, fade)[:, None]
            out[at(a): at(a) + len(cut)] = cut
            a += length
    paste(size - 32, size - 24, 8)
    paste(size - 24, size - 16, 4)
    paste(size - 16, size - 10, 2)
    paste(size - 10, size, 1)
    a, b = at(size - 16), at(size)
    ratio = 2 ** (np.linspace(0, 1, b - a) ** 1.5)                    # up one octave
    pos = np.cumsum(ratio) % (b - a - 2)
    i = pos.astype(int)
    f = (pos - i)[:, None]
    seg = out[a:b].copy()
    out[a:b] = seg[i] * (1 - f) + seg[i + 1] * f
    return out


def render(beat, p, seed):
    rng = np.random.default_rng(seed)
    step = 60 / beat.bpm / 4
    at = lambda s: int(round(s * step * SR))
    n = at(beat.steps) + int(1.5 * SR)
    music, drums, extras = (np.zeros((n, 2)) for _ in range(3))
    kit, cache = drum_kit(p, rng), {}
    lines, kicks, t0 = {"clean": [], "hard": []}, [], 0
    gain = np.zeros(n)

    def loop_audio(name, loop, late, key):
        notes = clips(beat.loops[loop], late)[name]
        tag = (name, key, tuple(notes))                               # the same notes are only ever played once
        if tag not in cache:
            cache[tag] = play_part(beat.parts[name], p["presets"].get(name), notes, key, step, rng, p)
        return cache[tag]

    for k, sec in enumerate(beat.sections):
        size, half, lp = sec["bars"] * 16, sec["bars"] * 8, beat.loops[sec["loop"]]
        here = np.zeros((at(size) + int(1.2 * SR), 2))
        for i, s in enumerate(range(0, size, 64)):
            for name in sec["halves"][s >= half and size > 64]:
                x = loop_audio(name, sec["loop"], i % 2 == 1, sec["key"])
                add(here, x, at(s))
        here *= (.1 if sec["bass"] or p.get("tone") else .135) * sec.get("push", 1) / (np.sqrt(np.mean(here[: at(size)] ** 2)) + 1e-9)          # the melody stays as loud when the drums and bass leave
        if sec.get("rap"):
            here = pocket(here)
        if sec.get("texture"):
            loop = here[: at(64) + 1]
            tex = level(texture(loop, step, seed + ord(sec["loop"])), .028 * sec["texture"])
            for s in range(0, size, 64):
                add(here, tex, at(s))
        hits = []
        if sec.get("build"):
            wet = reverb(here, rng, 2.5, 1.2)
            f = np.linspace(0, 1, len(here))[:, None] ** 2
            here = tighten(here * (1 - .35 * f) + wet * .35 * f, step, size)
            here = highpass(lowpass(here, np.geomspace(900, 17000, len(here)), .25), 200)
            hits = build_drums(sec["bars"])
            end = size - sec["hush"]
            add(extras, stereo(ins.riser(end * step, rng)), at(t0), .2)
        else:
            for s in range(0, size, 64):
                pattern = sec["drums"][s >= half and size > 64]
                hits += [(q + s, name, v) for q, name, v in lp.drums.get(pattern, [])]
            if sec["drums"][1] and not sec.get("hush"):
                hits = [h for h in hits if h[0] < size - 4] + fill(str(rng.choice(["roll", "triplet", "hole"])), size, rng)
            if sec.get("tension"):                                     # the open hat on every beat, plus noise, over the last two bars
                end = size - sec["hush"]
                hits += [(s, "open", .4 + .4 * (s - size + 32) / 32) for s in range(size - 32, end, 4)]
                y = ins.riser((end - size + 32) * step, rng)
                add(extras, stereo(y), at(t0 + size - 32), .1)
        if sec.get("ends"):
            here *= np.linspace(1, 0, len(here))[:, None] ** .7
        if p.get("room") and sec["bass"]:                                  # the synths step back so the 808 has the floor
            here = here * p["room"]
        add(music, here, at(t0))
        if sec["bass"]:
            kind = "hard" if sec["bass"] == "hard" else "clean"
            for r in range(16 * sec.get("bass_from", 0), size, 64):
                lines[kind] += [((t0 + r + s) * step, ln * step, m + sec["key"], sl + sec["key"] if sl else None)
                                for s, ln, m, sl in lp.bass["main" if sec["bass"] == "hard" else sec["bass"]]]
        for s, name, v in hits:
            x = kit[name][int(rng.integers(len(kit[name])))]
            add(drums, norm(x), at(t0 + s), v * LOUD[name])
            if name == "kick" or name == "rkick" and s % 4 == 0 and v >= .8:      # double kicks would pump the guitars away
                kicks.append(at(t0 + s))
        if sec.get("hit"):
            add(extras, ins.impact(rng, p), at(t0), .16)
            add(extras, norm(ins.crash(rng, p)), at(t0), .08)
        a, b = at(t0), at(t0 + size)
        gain[a:b] = np.linspace(sec["gain"] * .55, sec["gain"], b - a) if sec.get("build") else sec["gain"]
        gain[b:] = sec["gain"]
        t0 += size

    bass = np.zeros(n)
    for kind, line in lines.items():
        if not line:
            continue
        q = dict(p, bass_drive=p["bass_drive"] + 10, bass_top=p["bass_top"] * 1.8) if kind == "hard" else p
        y = ins.bass808(line, n / SR, q)[:n]
        on = np.abs(y) > .01
        bass[: len(y)] += y * (1.12 if kind == "hard" else 1) / (np.sqrt(np.mean(y[on] ** 2)) + 1e-9)
    duck, pump = np.ones(n), np.ones(n)
    for a in kicks:
        m = min(int(.05 * SR), n - a)
        duck[a: a + m] = np.minimum(duck[a: a + m], np.linspace(.4, 1, m))
        m = min(int(.2 * SR), n - a)
        pump[a: a + m] = np.minimum(pump[a: a + m], 1 - p["pump"] * np.linspace(1, 0, m) ** 1.5)
    bass *= BASS_LEVEL * p["bass_level"]
    music = level(reverb(music, rng, 1.1, p["space"]), .19 * p["synth_level"]) * pump[:, None]
    drums = norm(distort(drums, p["drum_drive"], "hard", .6)) * .5 * p["drum_level"]
    smooth = butter_filter(gain, "lowpass", 40, 1)[:, None]
    if p.get("dirty"):                                                    # everything but the 808 goes through one amp together
        music = music * (1 - p["dirty"]) + level(distort(music, 12, "tanh"), .19 * p["synth_level"]) * p["dirty"]
    mix = (music + stereo(bass * duck) + drums) * smooth

    t0 = 0
    for sec in beat.sections:                                             # the gap before a drop
        t0 += sec["bars"] * 16
        if sec.get("hush"):
            a, b = at(t0 - sec["hush"]), at(t0)
            mix[a:b] *= np.exp(-np.arange(b - a) / (.02 * SR))[:, None]
    mix += extras
    mix[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR))[:, None]
    if beat.tune:
        mix = shift(mix, beat.tune)
    out, pushed = clip_master(match_tone(mix, target=p.get("tone", TONE)), p["loudness"])
    return out, pushed
