"""Five ways Slayr songs are really built, each from a different song. They share no chords, sounds, drums or layout.

What the songs have in common, and what earlier versions got wrong: the 808 sits on one note for the whole song, the
harmony barely moves, the beat arrives within 13 seconds (or at zero), and then it keeps going so somebody can rap.
The riffs are written new every time. Only the method is borrowed. Measurements are in docs/feedback.md.
"""
import numpy as np
from .loop import Loop, STEPS, _sing, write_hook, write_run
from .songs import Beat, part, section

MINOR, PHRYGIAN, DORIAN = (0, 2, 3, 5, 7, 8, 10), (0, 1, 3, 5, 7, 8, 10), (0, 2, 3, 5, 7, 9, 10)
SCALES = {"minor": MINOR, "phrygian": PHRYGIAN, "dorian": DORIAN}
BARS = range(0, STEPS, 16)


def rhythm(rng, size=32, gaps=(1, 2, 3, 4), p=(.15, .4, .3, .15)):
    """A syncopated line of hits that fills `size` steps and starts on the one."""
    out, s = [], 0
    while s < size:
        g = int(rng.choice(gaps, p=p))
        out.append((s, min(g, size - s)))
        s += g
    return out


def twice(notes, size=32):
    return notes + [(s + size, *rest) for s, *rest in notes]


def every_bar(*hits):
    return [(b + s, k, v) for b in BARS for s, k, v in hits]


def hats(rng, busy=2, rolls=3):
    """Steady hats with a few fast rolls in different places every beat."""
    out = [(s, "hat", .85 if s % 4 == 0 else .5) for s in range(0, STEPS, busy)]
    for s in rng.choice([6, 14, 22, 28, 38, 44, 54, 60], size=rolls, replace=False):
        gap = float(rng.choice([.5, 1 / 3, 2 / 3]))
        out += [(int(s) + k * gap, "hat", .35 + .3 * k * gap) for k in range(int(2 / gap))]
    return out


def bass(lp, hits, turn=None):
    """One root note. `hits` is two bars of (step, length); `turn` is an optional slide at the very end of the loop."""
    m = lp.low(0)
    line = [(s, ln, m, None) for s, ln in twice(hits)]
    if turn is not None:
        s, ln, *_ = line[-1]
        line[-1] = (s, ln, m, m + turn)
    return line


def kicks(line, v=1):
    return [(s, "kick", v) for s, *_ in line]


def tune(rng, lp, kind):
    notes, home = (write_run if kind == "run" else write_hook)(rng, lp)
    one = _sing(lp, notes)
    end = _sing(lp, [x for x in notes if x[0] < 24] + [(24, home + 2), (28, home + int(rng.choice([1, 3, 4])))])
    return one + [(s + 32, ln, m) for s, ln, m in end]


def pulse(p, rng):
    """"Never Go Down": one note hammered in a rhythm, a plucked sequence, one huge octave stab, claps twice a bar."""
    lp = Loop(45 + p["root"], "pulse", [(0, 64, 0)], scale=SCALES[p["mode"]])
    beat = rhythm(rng)
    nudge = int(rng.choice([1, -1]))
    seq = [(s, g) for s, g in rhythm(rng, 16, (1, 2, 3), (.25, .5, .25))]
    line = [int(x) for x in rng.choice([0, 0, 4, 5, 7, 9, 11], size=len(seq))]
    line[0] = 7
    three = [int(x) for x in rng.permutation([7, 9, 11])]
    lp.custom = {
        "pulse": [(s + b, g * .7, lp.note(nudge if b and s < 6 else 0, 1)) for b in (0, 32) for s, g in beat],
        "seq": [(s + b, 1.1, lp.note(d + (1 if b == 48 and k % 3 == 0 else 0), 1)) for b in BARS for k, (s, _) in enumerate(seq) for d in [line[k]]],
        "stab": [(s, 2.8, lp.note(0, o) + f) for s in range(4, STEPS, 8) for o in (1, 2) for f in (0, 7)],
        "arp": [(b + s, .9, lp.note(three[k % 3] + o, 1)) for b in BARS for k, s in enumerate((0, 1, 2, 4, 6, 7, 9, 12)) for o in (0, 7)],
        "held": [(s, ln, lp.note(d, o)) for s, ln, d in ((0, 31.5, 0), (32, 5.8, nudge), (38, 25.5, 0)) for o in (1, 2)],
        "stacc": [(b + s, .9, lp.note(d, o)) for b in (0, 32) for s, d in ((0, 0), (4, 0), (6, 4), (8, 0), (12, 0), (16, 0), (18, 1), (20, 0), (24, 7), (26, 8), (28, 7)) for o in (1, 2)],
        "call": [(12, 3, lp.note(7, 2)), (28, 3, lp.note(7, 2)), (44, 2, lp.note(9, 2)), (46, 2, lp.note(11, 2)), (60, 3, lp.note(7, 2))],
    }
    one = bass(lp, [(0, 9), (10, 5.5), (16, 5.5), (22, 9)], 12)
    two = bass(lp, [(0, 5.5), (6, 3.5), (10, 11), (22, 3.5), (26, 5)])
    lp.bass = {"one": one, "two": two}
    clap = every_bar((4, "clap", 1.1), (12, "clap", 1.1), (12, "snare", .6))
    top = hats(rng) + every_bar((2, "open", .6), (10, "open", .6))
    lp.drums = {"one": kicks(one) + clap + top, "two": kicks(two) + clap + top + every_bar((7, "sn2", .5)), "ticks": top}
    parts = {
        "pulse": part("THUMB", .9, cut=110), "seq": part("pluck", .85, ["wide"], cut=250), "stab": part("SAWS", .75, ["wide"], cut=160),
        "arp": part("pluck", .5, ["delay", "wide"], cut=500), "held": part("STRINGS", .4, ["wide"], cut=200),
        "stacc": part("STRINGS", .55, ["wide"], cut=220), "call": part("lead", .6, ["delay"], cut=400),
    }
    return {"A": lp}, parts, [
        section("intro", 4, "pulse seq", gain=.75), section("intro 2", 4, "pulse seq stab", drums=("ticks",), gain=.8, tension=True, hush=2),
        section("hook", 8, "pulse seq stab", "pulse seq stab call", bass="one", drums=("one",), hit=True),
        section("verse", 8, "pulse stab", "pulse stab held", bass="one", drums=("one",), gain=.95, rap=True),
        section("verse 2", 8, "pulse stab stacc", bass="two", drums=("two",), gain=.96, rap=True, hush=2),
        section("hook 2", 8, "pulse seq stab stacc", "pulse seq stab stacc call", bass="two", drums=("two",), hit=True),
        section("break", 8, "arp held", "arp held seq", drums=(None, "ticks"), gain=.75, tension=True, hush=4),
        section("last hook", 8, "pulse seq stab arp", "pulse seq stab arp stacc call", bass="one", drums=("one", "two"), hit=True),
        section("outro", 4, "arp held", gain=.7, ends=True)]


def metal(p, rng):
    """"Flashout Freestyle": the beat is on from zero with one odd plinking riff, then real guitars and double kicks take over twice."""
    lp = Loop(45 + p["root"], "metal", [(0, 64, 0)], scale=PHRYGIAN)
    a, b, c = (int(x) for x in rng.choice([2, 4, 6, 8, 9], size=3, replace=False))
    cell = [(0, 14)] + [(int(s), d) for s, d in zip(sorted(rng.choice([2, 3, 4, 5, 6, 7], size=3, replace=False)), (a, b, 0))]
    riff = [(s + k, 1.4, lp.note(d if k % 32 < 24 or d == 14 else d + 1, 1)) for k in range(0, STEPS, 8) for s, d in cell]
    up = int(rng.choice([1, 2]))
    power = [(0, 2.5, 0), (5, 1.4, 0), (6, 4.5, 0), (12, 3.6, up), (16, 2.5, 0), (21, 1.4, 0), (22, 4.5, 0), (28, 3.6, int(rng.choice([4, 5, -1])))]
    solo = tune(rng, lp, "run")
    lp.custom = {
        "plink": riff, "ghost": [(s, 1, m + 12) for s, _, m in riff if s % 8],
        "chug": [(s, .75, lp.note(up if s % 16 >= 12 else 0)) for s in range(0, STEPS)],
        "power": [(s, ln, lp.note(d)) for s, ln, d in twice(power)],
        "solo": solo, "harmony": [(s, ln, m + (3 if (m + 3 - lp.root) % 12 in lp.scale else 4)) for s, ln, m in solo],
        "scream": [(16, 7, lp.note(7, 1)), (24, 7, lp.note(8, 1)), (48, 14, lp.note(11, 1))],
        "clean": [(s, 6, lp.note(d, 1)) for k in (0, 32) for s, d in ((k, 0), (k + 4, 4), (k + 8, 9), (k + 14, 8), (k + 20, 7), (k + 24, 4))],
    }
    one = bass(lp, [(0, 7), (8, 1.6), (10, 9), (22, 1.6), (24, 6)])
    two = bass(lp, [(0, 3.5), (4, 3.5), (10, 5.5), (16, 7), (26, 4.5)], -5)
    lp.bass = {"one": one, "two": two}
    roll = [(s + k * .5, "snare", .3 + .06 * k) for s in (12, 28, 60) for k in range(8 if s == 60 else 4)]
    base = every_bar((8, "clap", 1.1), (8, "snare", .8)) + hats(rng, 2, 2) + every_bar((14, "open", .7)) + roll
    blast = [(s, "rkick", .45 if s % 4 else .8) for s in range(0, STEPS)] + every_bar((4, "rsnare", 1), (12, "rsnare", 1)) + [(0, "crash", 1), (32, "crash", .8)]
    blast += [(s, "ropen", .6) for s in range(0, STEPS, 4)] + [(s, "rtom", .8) for s in (58, 59, 60, 61, 62, 63)]
    lp.drums = {"one": kicks(one) + base, "two": kicks(two) + base + every_bar((5, "sn3", .5), (13, "sn2", .5)), "blast": blast}
    parts = {
        "plink": part("PLINK", 1, ["delay"], cut=250), "ghost": part("pluck", .35, ["wide"], cut=600), "chug": part("MUTE", .8, ["wide"], cut=90),
        "power": part("GUITAR", .9, ["wide"], cut=80), "solo": part("GUITARLEAD", .8, ["delay"], cut=300), "harmony": part("GUITARLEAD", .55, ["wide"], cut=300),
        "scream": part("GUITARLEAD", .4, ["delay", "wide"], cut=400), "clean": part("PINCH", .8, ["wide", "delay"], cut=100),
    }
    return {"A": lp}, parts, [
        section("verse", 8, "plink", "plink ghost", bass="one", drums=("one",), gain=.93, rap=True),
        section("verse 2", 8, "plink chug", "plink chug scream", bass="two", drums=("two",), gain=.96, rap=True, hush=2),
        section("metal", 8, "chug power", "chug power solo", drums=("blast",), hit=True, push=1.5),
        section("hook", 8, "plink ghost chug", bass="one", drums=("one",), hit=True),
        section("verse 3", 8, "plink", "plink chug", bass="two", drums=("two",), gain=.95, rap=True, tension=True, hush=4),
        section("metal 2", 8, "chug power solo", "chug power solo harmony", drums=("blast",), hit=True, push=1.5),
        section("last hook", 8, "plink ghost chug scream", bass="one", drums=("one", "two"), hit=True),
        section("outro", 8, "clean", "clean scream", gain=.75, ends=True)]


def bounce(p, rng):
    """"Sloppy Joe": tall bright chord stabs with a hole in the rhythm and a lead you can sing, all there from the first beat."""
    other = int(rng.choice([5, 3, -1]))
    lp = Loop(45 + p["root"], "bounce", [(0, 24, 0), (24, 8, other), (32, 24, 0), (56, 8, other)], scale=DORIAN if p["mode"] == "dorian" else MINOR)
    holes = [(0, 3, 6, 11, 14), (0, 3, 7, 10, 12), (0, 2, 6, 10, 13), (0, 4, 7, 11, 14)][int(rng.integers(4))]
    root = lambda s: other if s % 32 >= 24 else 0
    stabs = [(b + s, 1.6, lp.note(root(b + s) + k, 1)) for b in BARS for s in holes for k in (0, 4, 6, 9, 11)]
    lead = tune(rng, lp, "bounce")
    lp.custom = {
        "stabs": stabs, "under": [(s, 1.8, lp.note(root(s)) + 12) for b in BARS for s in [b + h for h in holes]],
        "lead": lead, "high": [(s, ln, m + 12) for s, ln, m in lead if s >= 32],
        "piano": [(b + s, 7.5, lp.note(root(b + s) + k, 1)) for b in BARS for s in (0, 8) for k in (0, 4, 6, 9)], "keys lead": lead,
        "fill": [(28 + k, .9, lp.note(d, 2)) for k, d in enumerate((7, 6, 4, 2))] + [(60 + k, .9, lp.note(d, 2)) for k, d in enumerate((4, 6, 7, 9))],
    }
    line = [(b + s, max(1.4, min(4.5, n - s - .4)), lp.low(root(b + s)), None) for b in BARS for s, n in zip(holes, (*holes[1:], 16))]
    lazy = [(b + s, ln, lp.low(root(b + s)), None) for b in BARS for s, ln in ((0, 5.5), (holes[2], 1.6), (holes[3], 3))]
    lp.bass = {"one": line, "two": lazy}
    clap = every_bar((8, "clap", 1.15), (8, "snare", .5)) + [(s, "clap", .6) for s in (30, 62, 63)]
    perc = every_bar(*[(s, "perc", .7) for s in (3, 11)]) + [(s, "tom_l", .7) for s in (26, 58)] + [(s, "tom_r", .7) for s in (29, 61)]
    swing = [(b + s, "hat", v) for b in BARS for s, v in ((0, .8), (2, .4), (3, .7), (6, .8), (8, .5), (10, .7), (11, .4), (12, .8), (14, .6), (15, .4))]
    lp.drums = {"one": kicks(line) + clap + swing + perc, "two": kicks(lazy) + clap + swing, "ticks": swing}
    parts = {
        "stabs": part("chord", 1, ["squash", "wide"], cut=170, drive=p["chord_drive"]), "under": part("OSC3", .5, cut=100),
        "lead": part("lead", 1.05, ["delay"], cut=300, drive=p["lead_drive"]), "high": part("DIGITAL", .3, ["wide", "delay"], cut=600),
        "piano": part("PIANO", .8, ["wide"], cut=100), "keys lead": part("PIANO", 1, cut=250), "fill": part("pluck", .5, ["delay"], pan=.4, cut=500),
    }
    return {"A": lp}, parts, [
        section("hook", 8, "stabs under lead", "stabs under lead fill", bass="one", drums=("one",), gain=.97),
        section("verse", 8, "stabs under", "stabs under fill", bass="two", drums=("two",), gain=.92, rap=True, hush=2),
        section("hook 2", 8, "stabs under lead fill", "stabs under lead high fill", bass="one", drums=("one",), hit=True),
        section("piano", 8, "piano", "piano keys-lead", drums=(None, "ticks"), gain=.75, tension=True, hush=4),
        section("verse 2", 8, "stabs under", "stabs under piano", bass="two", drums=("two",), gain=.95, rap=True, hit=True, hush=2),
        section("last hook", 8, "stabs under lead high", "stabs under lead high piano fill", bass="one", drums=("one",), hit=True),
        section("outro", 4, "piano keys-lead", gain=.75, ends=True)]


def three(p, rng):
    """"Brain Fog": three different beats in one song. A driving synth bass part, then dark trap, then a club ending."""
    a = Loop(45 + p["root"], "drive", [(0, 32, 0), (32, 32, 5)], scale=MINOR)
    b = Loop(45 + p["root"], "dark", [(0, 64, 0)], scale=PHRYGIAN)
    row = [(0, 5, 2, 6), (5, 6, 0, 0), (3, 5, 0, 6)][int(rng.integers(3))]
    c = Loop(45 + p["root"], "club", [(16 * i, 16, d) for i, d in enumerate(row)], scale=MINOR)
    at = lambda lp, s: lp.at(s)[2]
    steps = [int(x) for x in rng.choice([0, 0, 0, 7, 4], size=8)]
    a.custom = {
        "drive": [(s, 1.5, a.low(at(a, s)) + 12 + (12 if steps[s // 2 % 8] == 7 else 7 if steps[s // 2 % 8] == 4 else 0)) for s in range(0, STEPS, 2)],
        "melody": tune(rng, a, "run"), "haze": [(s, 31, a.note(a.seat(at(a, s)) + k, 1)) for s in (0, 32) for k in (0, 4, 8, 9)],
    }
    bell = rhythm(rng, 32, (2, 3, 4, 6), (.2, .35, .3, .15))
    ring = [int(x) for x in rng.choice([7, 8, 9, 11, 4], size=len(bell))]
    b.custom = {
        "bell": twice([(s, g * .9, b.note(d, 1)) for (s, g), d in zip(bell, ring)]),
        "drone": [(s, 7.5, b.note(d)) for s, d in ((0, 0), (8, 0), (16, 0), (24, 1), (32, 0), (40, 0), (48, 0), (56, 1))],
        "siren": [(24, 7.5, b.note(8, 2)), (56, 7.5, b.note(7, 2))],
    }
    chord = lambda s: [c.note(c.seat(at(c, s)) + k, 1) for k in (0, 4, 7, 9, 11)]
    c.custom = {
        "club": [(s + k, 1.5, m) for s in range(0, STEPS, 8) for k in (0, 3, 6) for m in chord(s)],
        "anthem": tune(rng, c, "bounce"), "offbeat": [(s, 1.6, c.low(at(c, s)) + 12) for s in range(2, STEPS, 4)],
        "haze": [(16 * i, 15.8, m) for i in range(4) for m in chord(16 * i)[:4]],
    }
    long = bass(b, [(0, 13), (16, 5.5), (22, 9)], 1)
    b.bass = {"one": long, "two": bass(b, [(0, 5.5), (6, 9), (16, 3.5), (20, 1.6), (22, 9)])}
    c.bass = {"club": [(s, 1.7, c.low(at(c, s)), None) for s in range(2, STEPS, 4)]}
    a.drums = {"light": every_bar((0, "rkick", .8), (4, "rsnare", .8), (7, "rkick", .5), (10, "rkick", .8), (12, "rsnare", .8)) + [(s, "ropen", .5) for s in range(2, STEPS, 4)]}
    dark = every_bar((8, "clap", 1.1), (8, "snare", .9), (15, "sn2", .4))
    b.drums = {"one": kicks(b.bass["one"]) + dark + hats(rng, 1, 3), "two": kicks(b.bass["two"]) + dark + hats(rng, 1, 5)}
    four = [(s, "kick", 1.1) for s in range(0, STEPS, 4)] + [(s, "open", .9) for s in range(2, STEPS, 4)]
    c.drums = {"four": four, "four clap": four + every_bar((4, "clap", 1), (12, "clap", 1)) + [(s, "hat", .4) for s in range(STEPS)]}
    parts = {
        "drive": part("THUMB", 1, cut=60), "melody": part("DIGITAL", .7, ["delay"], cut=300), "haze": part("pad", .55, ["wide"], cut=200),
        "bell": part("PLINK", 1, ["delay", "wide"], cut=300), "drone": part("GRIT", .5, ["wide"], cut=120), "siren": part("SOFT", .35, ["delay", "wide"], cut=500),
        "club": part("SAWS", 1, ["wide"], cut=170), "anthem": part("lead", .9, ["delay"], cut=300, drive=p["lead_drive"]), "offbeat": part("OSC3", .5, cut=100),
    }
    return {"A": a, "B": b, "C": c}, parts, [
        section("part one", 8, "drive melody", "drive melody haze", drums=(None, "light"), gain=.8, tension=True, hush=4),
        section("dark verse", 8, "bell drone", loop="B", bass="one", drums=("one",), gain=.98, rap=True, hit=True),
        section("dark verse 2", 8, "bell drone siren", loop="B", bass="two", drums=("two",), gain=.98, rap=True),
        section("dark hook", 8, "bell drone siren", loop="B", bass="one", drums=("one", "two"), hit=True),
        section("build", 4, "haze club", loop="C", gain=.9, build=True, hush=4),
        section("club", 8, "club offbeat anthem", loop="C", bass="club", drums=("four", "four clap"), hit=True),
        section("club 2", 8, "club offbeat anthem haze", loop="C", bass="club", drums=("four clap",), hit=True),
        section("outro", 8, "haze", "haze melody", gain=.7, ends=True)]


def sing(p, rng):
    """"Holding": one soft guitar and synth line that never stops, over a hard 808 on one note. In and out, three times."""
    lp = Loop(45 + p["root"], "sing", [(0, 64, 0)], scale=SCALES[p["mode"]])
    run = tune(rng, lp, "run")
    lp.custom = {
        "pick": run, "soft": [(s, ln * 1.1, m) for s, ln, m in run], "warm": [(s, 15.8, lp.note(d + k, 1)) for s, d in zip(BARS, (0, 0, int(rng.choice([5, 3])), 0)) for k in (0, 4, 8, 9)],
        "low pick": [(b + s, 3.5, lp.note(d)) for b in BARS for s, d in ((0, 0), (6, 4), (12, 7))],
        "echo": [(s + 1, .9, m + 12) for s, _, m in run if s % 8 in (2, 6)],
        "sky": [(0, 15, lp.note(11, 1)), (16, 15, lp.note(9, 1)), (32, 15, lp.note(12, 1)), (48, 15, lp.note(9, 1))],
    }
    one = bass(lp, [(0, 5.5), (6, 3.5), (12, 3.5), (18, 5), (26, 5)], 12)
    two = bass(lp, [(0, 2.6), (3, 6), (14, 1.6), (16, 5.5), (22, 3.5), (28, 3.5)])
    lp.bass = {"one": one, "two": two}
    clap = every_bar((8, "clap", 1.1), (8, "snare", .7))
    top = hats(rng, 2, 4)
    broken = every_bar((0, "rkick", 1), (4, "rsnare", 1), (7, "rsnare", .3), (10, "rkick", .9), (12, "rsnare", 1)) + [(s, "ropen", .4) for s in range(2, STEPS, 4)]
    lp.drums = {"one": kicks(one) + clap + top, "two": kicks(two) + clap + top + every_bar((14, "open", .7)), "ticks": top, "broken": broken}
    parts = {
        "pick": part("PINCH", 1, ["wide"], cut=150), "soft": part("SOFT", .6, ["delay"], cut=250), "warm": part("WARM", .5, ["wide"], cut=180),
        "low pick": part("PINCH", .6, cut=80), "echo": part("XYLO", .4, ["delay", "wide"], cut=500), "sky": part("STRINGS", .45, ["wide"], cut=300),
    }
    return {"A": lp}, parts, [
        section("intro", 8, "pick low-pick", "pick low-pick soft", drums=(None, "ticks"), gain=.75, tension=True, hush=4),
        section("hook", 8, "pick soft warm", bass="one", drums=("one",), hit=True),
        section("away", 4, "pick low-pick echo", drums=("broken",), gain=.75, hush=2),
        section("verse", 8, "low-pick warm", "low-pick warm echo", bass="two", drums=("two",), gain=.95, rap=True, hit=True),
        section("verse 2", 8, "pick warm", bass="one", drums=("one",), gain=.95, rap=True),
        section("hook 2", 8, "pick soft warm echo", "pick soft warm echo sky", bass="two", drums=("two",), hit=True),
        section("away 2", 4, "low-pick sky soft", drums=("ticks",), gain=.75, tension=True, hush=4),
        section("last hook", 8, "pick soft warm sky", "pick soft warm sky echo", bass="one", drums=("one", "two"), hit=True),
        section("outro", 4, "pick low-pick", gain=.7, ends=True)]


BLUEPRINTS = {"pulse": pulse, "metal": metal, "bounce": bounce, "three": three, "sing": sing}


def compose_blueprint(p, seed):
    from .dirty import DIRTY
    loops, parts, sections = {**BLUEPRINTS, **DIRTY}[p["concept"]](p, np.random.default_rng(seed))
    parts = {k.replace(" ", "-"): v for k, v in parts.items()}
    for lp in loops.values():
        lp.custom = {k.replace(" ", "-"): v for k, v in lp.custom.items()}
        lp.lead = next((lp.custom[k] for k in ("hook", "melody", "anthem", "lead", "pick", "seq", "plink", "bell") if k in lp.custom), [])
    used = {x for s in sections for h in s["halves"] for x in h}
    return Beat(p["bpm"], p["tune"], loops, {k: v for k, v in parts.items() if k in used}, sections)
