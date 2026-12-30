"""Five dirty beats that start from Vandal, the best scored beat so far.

Measured next to every later beat, Vandal was about 2 dB louder, had three to seven times the energy between 250 and
800 Hz, a far more distorted 808 and squelched textures. Later versions were cleaned up to match released songs, and
that is when the notes turned to "plain" and "corny". So the dirt is back, and what Vandal lacked is added: a hook that
is there from the first second, a buildup, and a layout that belongs to one beat only.

The drops follow three real ones, measured second by second. When the beat lands, the synths step BACK about 5 dB and
nothing new joins them. What arrives is a long 808 and bright hats, after a very short silence. Stacking guitars and
chords on the drop, which is what this did first, buries the 808 and makes the drop feel small.
"""
import numpy as np
from .blueprints import BARS, MINOR, PHRYGIAN, bass, every_bar, hats, kicks, twice
from .loop import Loop, STEPS
from .songs import part, section

RHYTHMS = [(0, 3, 6, 8, 11), (0, 3, 6, 10, 12), (0, 2, 6, 8, 14), (0, 4, 6, 10), (0, 3, 4, 8, 11, 12), (0, 6, 8, 10, 12), (0, 2, 3, 6, 10)]
DARK_NOTES = (4, 6, 7, 9, 10, 11, 13, 14)                                   # fifth, flat seven, root, flat three, four: nothing sweet


def motif(rng, tries=800):
    """One bar you can hum, said three times with a different ending, then answered by a fall back home.

    It hammers a note, makes one jump, and stays on the notes rage leads live on. Returns (step, length, degree) for four bars."""
    best = None
    for _ in range(tries):
        rhythm = RHYTHMS[int(rng.integers(len(RHYTHMS)))]
        k = int(rng.integers(1, 6))
        line = []
        for _ in rhythm:
            line.append(k)
            k = int(np.clip(k + rng.choice([-2, -1, 0, 1, 2, 3], p=[.14, .25, .27, .18, .1, .06]), 0, len(DARK_NOTES) - 1))
        moves = np.abs(np.diff(line))
        pts = 1.5 * (1 <= np.sum(moves == 0) <= 2) + 1.2 * (np.sum(moves >= 2) == 1) + (2 <= np.ptp(line) <= 4) + .8 * (line[0] in (2, 3, 5)) + rng.normal(0, .3)
        if best is None or pts > best[0]:
            best = (pts, rhythm, line)
    _, rhythm, line = best
    other = line[:-1] + [int(np.clip(line[-1] + rng.choice([-1, 1, 2]), 0, 7))]
    fall = [(0, 4), (3, 3), (6, 3), (8, 2)]
    bars = [list(zip(rhythm, line)), list(zip(rhythm, other)), list(zip(rhythm, line)), fall]
    notes = [(16 * b + s, DARK_NOTES[k]) for b, bar in enumerate(bars) for s, k in bar]
    ends = [s for s, _ in notes[1:]] + [STEPS]
    return [(s, min(e - s - .15, 5), d) for (s, d), e in zip(notes, ends)]


def base(p, rng, scale=MINOR):
    """The parts every dirty beat can reach for: hook, pulse, power chords, chugs and squelched noise."""
    lp = Loop(45 + p["root"], "dirty", [(0, 64, 0)], scale=scale)
    hook = [(s, ln, lp.note(d, 1)) for s, ln, d in motif(rng)]
    low = lp.low(0) + 12
    turn = int(rng.choice([1, 5, 6]))
    power = [(0, 5.5, 0), (6, 1.5, 0), (8, 7, 0), (16, 5.5, 0), (22, 1.5, 0), (24, 7, turn - 7 if turn > 4 else turn)]
    lp.custom = {
        "hook": hook, "hook up": [(s, ln, m + 12) for s, ln, m in hook if s % 32 >= 16], "hook low": [(s, ln, m - 12) for s, ln, m in hook],
        "clean": hook, "keys": hook + [(b, 15, lp.note(d, 0)) for b, d in zip(BARS, (0, 0, 5, 6))],
        "harm": [(s, ln, m + 7) for s, ln, m in hook],
        "pulse": [(s, 1.4, low + (12 if s % 16 == 14 else 0)) for s in range(0, STEPS, 2)],
        "power": twice([(s, ln, lp.root - 12 + lp.scale[d % 7] + 12 * (d // 7) + (12 if lp.root < 45 else 0)) for s, ln, d in power]),
        "chug": [(s, .8, low + (1 if s % 32 >= 28 else 0)) for s in range(STEPS) if s % 16 not in (3, 7, 13)],
        "scatter": [(s, 1.4, lp.note(d, 1) + 12 * o) for b in BARS for s, d, o in [(b + 2 * i, d, o) for i, (d, o) in enumerate(((0, 0), (2, 1), (1, 0), (2, 0), (1, 1), (2, 1), (1, 0), (6, 0)))]],
        "slab": [(b, 15, lp.note(d, 0) + f) for b, d in zip(BARS, (0, 0, 0, turn - 7 if turn > 4 else turn)) for f in (0, 7, 12, 19)],
        "bends": [(12, 4, lp.note(8, 1)), (28, 4, lp.note(7, 1)), (44, 4, lp.note(8, 1)), (56, 7, lp.note(11, 1))],
        "smoke": [(0, 30, lp.note(0, 1)), (32, 30, lp.note(0, 1) + 1)],
    }
    return lp


def drums(lp, rng, back=(8,), busy=2):
    snare = every_bar(*[(s, k, v) for s in back for k, v in (("clap", 1.1), ("snare", .9))])
    top = hats(rng, busy, 4) + every_bar((10, "open", .6))
    roll = [(56 + k * .5, "snare", .3 + .045 * k) for k in range(16)]
    live = every_bar((0, "rkick", 1), (3, "rkick", .8), (6, "rkick", .9), (10, "rkick", 1), (4, "rsnare", 1), (12, "rsnare", 1), *[(s, "ropen", .6) for s in (0, 4, 8, 12)])
    live += [(0, "crash", 1), (32, "crash", .8)] + [(s, "rtom", .8) for s in (58, 59, 60, 61, 62, 63)]
    lp.drums = {name: kicks(line) + snare + top for name, line in lp.bass.items()}
    lp.drums |= {"live": live, "ticks": top, "turn": kicks(lp.bass["one"]) + snare + top + roll}


# the hook is always the loudest synth, so the tune stays clear however dirty the rest gets
RACK = {
    "hook": part("lead", 1.5, ["squash", "delay"], cut=280, drive=9), "hook-up": part("SAWS", .5, ["wide"], cut=500, drive=6), "hook-low": part("GUITARLEAD", .8, ["wide"], cut=180),
    "harm": part("GUITARLEAD", .5, ["wide"], cut=350), "pulse": part("GRIT", .55, ["gate"], cut=110, drive=6), "power": part("GUITAR", 1, ["wide"], cut=80, drive=4),
    "chug": part("MUTE", .8, ["wide"], cut=80, drive=4), "scatter": part("pluck", .6, ["wide", "crush"], cut=350, drive=8), "slab": part("chord", .6, ["squash", "wide"], cut=150, drive=12),
    "bends": part("GUITARLEAD", .42, ["delay"], pan=-.4, cut=400), "smoke": part("pad", .34, ["squelch"], pan=.3, cut=400), "clean": part("PINCH", .9, ["delay"], cut=150),
    "keys": part("PIANO", .9, ["wide"], cut=150, drive=5), "plink": part("PLINK", .9, ["delay"], cut=250, drive=6),
}


def rack(**swap):
    return {**RACK, **swap}


def wreck(p, rng):
    """Vandal again with a hook: a pulsing root, live drums and guitar crashing in twice."""
    lp = base(p, rng, PHRYGIAN)
    lp.bass = {"one": bass(lp, [(0, 5.5), (6, 3.5), (10, 5.5), (16, 7), (24, 3.5)], 12), "two": bass(lp, [(0, 2.6), (3, 1), (4, 3.5), (8, 1.6), (11, 4), (16, 5.5), (22, 5)])}
    drums(lp, rng)
    return {"A": lp}, rack(), [
        section("intro", 4, "hook smoke", "hook smoke pulse", gain=.85, tension=True, hush=2),
        section("drop", 8, "hook", "hook scatter", bass="one", drums=("one", "turn"), hit=True),
        section("verse", 8, "pulse scatter smoke", bass="two", drums=("two",), gain=.94, rap=True, hush=2),
        section("live", 4, "power chug bends", drums=("live",), hit=True, push=1.4),
        section("verse 2", 8, "pulse slab", "pulse slab scatter", bass="one", drums=("one",), gain=.95, rap=True),
        section("build", 8, "hook smoke", "hook smoke chug harm", gain=.85, build=True, hush=3),
        section("climax", 8, "hook hook-up", "hook hook-up scatter", bass="two", drums=("two", "turn"), hit=True),
        section("live 2", 4, "hook power chug harm", drums=("live",), hit=True, push=1.4),
        section("outro", 4, "hook-low smoke", gain=.8, ends=True)]


def solo(p, rng):
    """The guitar carries the hook alone, then the whole band and the 808 land under it."""
    lp = base(p, rng)
    lp.bass = {"one": bass(lp, [(0, 9), (10, 3.5), (16, 9), (26, 4)]), "two": bass(lp, [(0, 5.5), (6, 5.5), (14, 1.5), (16, 5.5), (22, 7)], 12)}
    drums(lp, rng)
    return {"A": lp}, rack(hook=part("GUITARLEAD", 1.6, ["wide", "delay"], cut=250)), [
        section("intro", 8, "clean", "clean hook chug", drums=(None, "ticks"), gain=.85, tension=True, hush=4),
        section("drop", 8, "hook", "hook harm", bass="one", drums=("one",), hit=True),
        section("verse", 8, "chug smoke", "chug smoke clean", bass="two", drums=("two",), gain=.93, rap=True),
        section("hook", 8, "hook", "hook clean", bass="one", drums=("one", "turn"), hit=True, hush=4),
        section("alone", 4, "clean hook-low", gain=.8, tension=True, hush=4),
        section("climax", 8, "hook power harm chug", drums=("live",), hit=True, push=1.4),
        section("last hook", 8, "hook harm", "hook harm hook-up", bass="two", drums=("two",), hit=True),
        section("outro", 4, "clean", gain=.75, ends=True)]


def sprint(p, rng):
    """Fast, claps twice a bar, driven by a dirty synth bass. It wastes no time: the 808 lands within six seconds."""
    lp = base(p, rng)
    lp.bass = {"one": bass(lp, [(0, 3.5), (4, 1.6), (6, 5.5), (12, 3.5), (16, 3.5), (20, 1.6), (22, 5.5)]), "two": bass(lp, [(0, 13), (16, 5.5), (22, 7)], 12)}
    drums(lp, rng, back=(4, 12))
    return {"A": lp}, rack(pulse=part("THUMB", .95, cut=60, drive=8), hook=part("SAWS", 1.5, ["squash", "delay", "wide"], cut=280, drive=8)), [
        section("intro", 4, "hook pulse", drums=("ticks",), gain=.9, tension=True, hush=2),
        section("drop", 8, "hook", "hook scatter", bass="one", drums=("one",), hit=True),
        section("verse", 8, "pulse smoke", "pulse smoke scatter", bass="one", drums=("one",), gain=.93, rap=True, hush=2),
        section("hook 2", 8, "hook", "hook hook-up", bass="two", drums=("two", "turn"), hit=True),
        section("half", 8, "slab hook-low", bass="two", drums=("two",), gain=.95, rap=True),
        section("build", 4, "hook pulse", gain=.85, build=True, hush=4),
        section("climax", 8, "hook hook-up", "hook hook-up scatter", bass="one", drums=("one", "turn"), hit=True),
        section("outro", 4, "pulse smoke", gain=.8, ends=True)]


def haunt(p, rng):
    """Slow and heavy: a strange key riff, a long 808, almost nothing else until a wall lands."""
    lp = base(p, rng, PHRYGIAN)
    lp.bass = {"one": bass(lp, [(0, 13), (14, 1.6), (16, 9), (26, 5)]), "two": bass(lp, [(0, 5.5), (6, 9), (16, 2.6), (19, 2.6), (22, 9)], 12)}
    drums(lp, rng, busy=1)
    return {"A": lp}, rack(hook=part("PLINK", 1.6, ["delay", "wide"], cut=250, drive=7)), [
        section("intro", 4, "hook", "hook smoke", gain=.85, hush=4),
        section("verse", 8, "hook smoke", bass="one", drums=("one",), gain=.96, rap=True, hit=True),
        section("verse 2", 8, "hook-low smoke scatter", bass="two", drums=("two",), gain=.96, rap=True, hush=4),
        section("wall", 8, "hook", "hook bends", bass="one", drums=("one", "turn"), hit=True),
        section("empty", 8, "smoke hook-low", "smoke hook-low hook", drums=(None, "ticks"), gain=.8, tension=True, hush=3),
        section("wall 2", 8, "hook harm", "hook harm scatter", bass="two", drums=("two",), hit=True),
        section("outro", 4, "hook smoke", gain=.8, ends=True)]


def crash(p, rng):
    """Starts as piano and one voice of melody, then the same tune gets smashed through every amp."""
    lp = base(p, rng)
    lp.bass = {"one": bass(lp, [(0, 7), (8, 1.6), (11, 4), (16, 7), (24, 3.5)], 12), "two": bass(lp, [(0, 3.5), (6, 3.5), (12, 3.5), (18, 3.5), (24, 5)])}
    drums(lp, rng)
    return {"A": lp}, rack(), [
        section("intro", 8, "keys", "keys smoke clean", gain=.85, tension=True, hush=4),
        section("drop", 8, "hook hook-low", "hook hook-low scatter", bass="one", drums=("one", "turn"), hit=True),
        section("verse", 8, "slab pulse", "slab pulse keys", bass="two", drums=("two",), gain=.93, rap=True, hush=2),
        section("breath", 4, "keys", drums=("ticks",), gain=.8),
        section("build", 4, "keys hook chug", gain=.88, build=True, hush=3),
        section("climax", 8, "hook hook-low hook-up", "hook hook-low hook-up scatter", bass="one", drums=("one",), hit=True),
        section("crash", 8, "hook power chug harm", drums=("live",), hit=True, push=1.4),
        section("outro", 4, "keys", gain=.75, ends=True)]


DIRTY = {"wreck": wreck, "solo": solo, "sprint": sprint, "haunt": haunt, "crash": crash}
