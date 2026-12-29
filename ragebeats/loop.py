"""Writes the loop a beat is made of, the way it's done on Slayr's own production streams.

Each loop is 4 bars, everything on the grid: tall stacked chords, a lead simple enough to sing, lines that answer it,
an 808 that follows the chords and then shuts up, and several drum patterns to switch between.
A beat has two loops in the same key. Positions are 16th-note steps.
"""
from dataclasses import dataclass
import numpy as np

SCALE = (0, 2, 3, 5, 7, 8, 10)
STEPS = 64                                              # 4 bars
# scale degree per chord. "swap" changes chord every beat, "long" holds and pushes.
SWAPS = [(5, 6, 5, 6, 0, 6, 0), (3, 4, 3, 4, 5, 6, 5), (0, 6, 0, 6, 5, 6, 5), (5, 4, 5, 4, 0, 2, 0), (5, 6, 5, 6, 0, 2, 3)]
LONGS = [(5, 6, 0, 2), (5, 6, 0, 4), (3, 5, 0, 6), (0, 2, 5, 6), (5, 0, 6, 4)]
PUSHES = [(0, 6, 16, 22), (0, 10, 16, 26), (0, 8, 16, 22), (0, 6, 14, 22)]


@dataclass
class Loop:
    root: int
    chords: list                                        # (step, length, degree)
    lead: list                                          # (step, length, midi)
    arp: list
    bass: dict                                          # name -> [(step, length, midi, slide)]
    drums: dict                                         # name -> [(step, sound, velocity)]

    def note(self, d, octave=0):
        return self.root + 12 * octave + SCALE[d % 7] + 12 * (d // 7)

    def stack(self, tall=True):
        """Every chord as one tall block, the same shape sliding up and down."""
        shape = (0, 4, 7, 9, 11, 13, 14, 16) if tall else (7, 9, 11, 14)
        return [(s, ln, self.note(d + k, 1)) for s, ln, d in self.chords for k in shape]

    def low(self, d):
        m = self.note(d)
        while m > 41:
            m -= 12
        while m < 30:
            m += 12
        return m


def _chords(motion, rng):
    if motion == "swap":
        row = SWAPS[int(rng.integers(len(SWAPS)))]
        two = [(4 * k, 3.6, d) for k, d in enumerate(row)]                          # seven beats, then a beat of air
        last = [(*x[:2], x[2] if k < 5 else row[k] + 1) for k, x in enumerate(two)]
    else:
        row, at = LONGS[int(rng.integers(len(LONGS)))], PUSHES[int(rng.integers(len(PUSHES)))]
        ends = (*at[1:], 30)
        two = [(s, e - s - .4, d) for s, e, d in zip(at, ends, row)]
        last = two[:-1] + [(two[-1][0], two[-1][1], row[-1] + (1 if rng.random() < .5 else -2))]
    return two + [(s + 32, ln, d) for s, ln, d in last]


def _bar(rng, d):
    """One bar of lead: two or three long notes on the beat, sometimes with a quick pickup into one of them."""
    beats = sorted(int(x) for x in rng.choice([0, 4, 8, 12], size=int(rng.integers(2, 4)), replace=False))
    out = []
    for k, s in enumerate(beats):
        d += int(rng.choice([-5, -3, -2, -1, 1, 2, 3, 4], p=[.08, .1, .18, .16, .18, .14, .1, .06]))
        d = int(np.clip(d, -1, 9))
        gap = (beats[k + 1] if k + 1 < len(beats) else 16) - s
        if s and rng.random() < .4:
            out.append((s - 1, 1, d - 1))
        out.append((s, min(gap - 1, int(rng.choice([2, 3, 3, 4, 6]))), d))
    return out, d


def _lead(rng, chords):
    def under(s):
        return next((d for a, ln, d in reversed(chords) if a <= s), chords[0][2])
    best = None
    for _ in range(500):
        call, d = _bar(rng, int(rng.choice([4, 7, 9])))
        answer, d = _bar(rng, d)
        end, _ = _bar(rng, d)
        notes = [(s + 16 * b, ln, x) for b, bar in enumerate((call, answer, call, end)) for s, ln, x in bar]
        deg = np.array([x for _, _, x in notes])
        fits = np.mean([(x - under(s)) % 7 in (0, 2, 4, 6) for s, ln, x in notes if ln > 1])
        jump = np.abs(np.diff(deg))
        pts = 4 * fits + (np.ptp(deg) >= 5) + (jump.max() >= 3) + 1.5 * np.mean(jump <= 2) - 2 * np.mean(jump == 0)
        pts += .8 * (notes[0][0] == 0) - abs(len(notes) - 12) * .15 + rng.normal(0, .2)
        if best is None or pts > best[0]:
            best = (pts, notes)
    return best[1]


def _counter(lead, chords, rng):
    """Short answers in the gaps the lead leaves."""
    busy = {x for s, ln, _ in lead for x in range(int(s), int(s + ln) + 1)}
    out = []
    for b in range(0, STEPS, 8):
        free = [s for s in range(b, b + 8, 2) if s not in busy]
        if len(free) >= 2 and rng.random() < .85:
            d = next(x for a, ln, x in reversed(chords) if a <= b)
            line = [(9, 11, 14), (14, 11, 9), (11, 9, 11), (9, 14, 11)][int(rng.integers(4))]
            out += [(s, 1.6, d + line[k % 3]) for k, s in enumerate(free[:3])]
    return out or [(28, 1.6, chords[-1][2] + 9), (30, 1.6, chords[-1][2] + 11)]


def _drums(hits, rng, bounce, open_at):
    """Six different beats to play the same loop with. Hats copy the rhythm of the 808 in the main ones."""
    bars = [16 * b for b in range(4)]
    clap = [(b + 8, "clap", 1) for b in bars] + [(b + 8, "snare", .75) for b in bars]
    follow = {s + e for s in hits for e in (0, 2)} | {b + x for b in bars for x in (0, 8)}
    hats = [(s, "hat", .8 if s in hits else .5) for s in sorted(follow) if s < STEPS]
    rolls = [(28 + k * .5, "hat", .35 + .06 * k) for k in range(8)] + [(56 + k * 2 / 3, "hat", .3 + .04 * k) for k in range(12)]
    eighths = [(s, "hat", .75 if s % 4 == 0 else .5) for s in range(0, STEPS, 2)]
    ghost = [(14, "clap", .6), (18, "clap", .6), (46, "clap", .6), (50, "clap", .6)] if bounce else [(13, "snare", .4), (29, "snare", .55), (45, "snare", .4), (61, "snare", .55)]
    opens = [(b + open_at, "open", .6) for b in bars]
    kick = [(s, "kick", .85) for s in hits]
    perc = [(b + x, "perc", v) for b in bars for x, v in ((3, .7), (6, .5), (11, .7))]
    toms = [(b + x, k, .7) for b in bars[1::2] for x, k in ((10, "tom_l"), (11, "tom_r"), (13, "tom_l"), (14, "tom_r"))]
    club = [(s, "kick", 1) for s in range(0, STEPS, 4)] + [(b + s, k, v) for b in bars for s in (4, 12) for k, v in (("clap", .9), ("rsnare", .7))]
    broken = [(b + s, "rkick", 1) for b in bars for s in (0, 6, 10)] + [(b + s, "rsnare", 1) for b in bars for s in (4, 12)]
    broken += [(b + s, "rsnare", .35) for b in bars for s in (7, 9, 15)] + [(b + s, "ropen", .5) for b in bars for s in range(0, 16, 4)]
    return {
        "groove": kick + clap + hats + rolls + opens,
        "bounce": kick + clap + ghost + eighths + perc,
        "full": kick + clap + ghost + eighths + rolls + opens + perc + toms + [(0, "crash", .6)],
        "half": [(b + s, "rkick", 1) for b in bars for s in (0, 3)] + [(b + 8, k, 1) for b in bars for k in ("rsnare", "clap")] + [(b + s, "ropen", .6) for b in bars for s in (0, 4, 8, 12)] + toms,
        "club": club + [(s, "open", .6) for s in range(2, STEPS, 4)] + eighths + [(0, "crash", .7), (32, "crash", .5)],
        "broken": broken + eighths + [(0, "crash", .6)],
        "rush": club + broken + [(s, "hat", .5) for s in range(STEPS)] + [(b, "crash", .55) for b in bars],
        "light": clap + hats, "hats": hats + perc,
    }


def write_loop(p, rng, motion=None, second=False):
    lp = Loop(45 + p["root"], _chords(motion or p["motion"], rng), [], [], {}, {})
    lead = _lead(rng, lp.chords)
    turn, _ = _bar(rng, lead[-1][2] + 2)                             # the repeat ends differently, so 8 bars never loop exactly
    lp.lead = [(s, ln, lp.note(d, 2)) for s, ln, d in lead]
    lp.lead2 = [x for x in lp.lead if x[0] < 47] + [(s + 48, ln, lp.note(d, 2)) for s, ln, d in turn]
    lp.counter = [(s, ln, lp.note(d, 2)) for s, ln, d in _counter(lead, lp.chords, rng)]
    climb = [[0, 2, 4, 7, 9, 11, 14, 16], [0, 4, 7, 9, 7, 4, 9, 11], [14, 11, 9, 7, 11, 9, 7, 4]][int(rng.integers(3))]
    held = lambda s: next((x for x in reversed(lp.chords) if x[0] <= s), None)
    for s in range(STEPS):
        m = lp.note(held(s)[2] + climb[s % 8], 2)
        lp.arp.append((s, .8, m - 12 if m > 100 else m))
    dots = [s for b in range(0, STEPS, 16) for s in (b, b + 3, b + 6, b + 9, b + 12, b + 14)]
    lp.plug = [(s, 1.2, lp.note(held(s)[2] + (7, 9, 11, 9, 7, 11)[k % 6], 1)) for k, s in enumerate(dots)]

    rest = int(rng.choice([26, 28]))
    hits = [(s, d) for s, _, d in lp.chords if s % 32 < rest]
    if len(lp.chords) < 10:                                          # keep it driving between held chords
        hits += [(s, held(s)[2]) for s in (12, 44) if all(abs(s - h) >= 4 for h, _ in hits)]
        hits.sort()
    line = lambda hits: [(s, max(1, min(hits[k + 1][0] if k + 1 < len(hits) else STEPS, s // 32 * 32 + rest) - s - .7), lp.low(d), None)
                         for k, (s, d) in enumerate(hits)]
    main, switch = line(hits), []
    for k, (s, ln, m, _) in enumerate(main):
        if s % 32 >= 16 and ln >= 2.5:
            switch += [(s, ln / 2, m, None), (s + ln / 2 // .5 * .5, ln / 2 - .3, m + 12, None)]
        else:
            switch.append((s, ln, m, m + 12 if k == len(main) - 1 else None))
    spots = [(0, 3, 6, 14, 16, 22), (0, 6, 8, 16, 19, 24), (0, 4, 10, 16, 20, 23), (0, 7, 10, 16, 23, 25)][int(rng.integers(4))]
    jump = line([(s + b, held(s + b)[2]) for b in (0, 32) for s in spots if s < rest])
    jump = [(s, ln, m, (m + 12 if m <= 41 else None) if k % 6 == 5 else None) for k, (s, ln, m, _) in enumerate(jump)]
    sub = [(s, min(ln, 8), m, None) for s, ln, m, _ in line([(b, held(b)[2]) for b in (0, 16, 32, 48)])]
    lp.bass = {"main": main, "switch": switch, "jump": jump, "sub": sub}
    lp.drums = _drums([s for s, *_ in main], rng, p["bounce"], p["open_at"])
    return lp


def chop(lp):
    """The first bar of a loop, repeated and pitched down an octave. Slayr did this to a guitar loop on Avant Nova."""
    first = [(s, min(ln, 16 - s), d) for s, ln, d in lp.chords if s < 16]
    new = Loop(lp.root, [(s + b, ln, d) for b in range(0, STEPS, 16) for s, ln, d in first], [], [], {}, lp.drums)
    bar = [x for x in lp.lead if x[0] < 15]
    new.lead = new.lead2 = [(s + b, ln, m - 12) for b in range(0, STEPS, 16) for s, ln, m in bar]
    new.counter, new.arp, new.plug = lp.counter, lp.arp, lp.plug
    d = first[0][2]
    spots = [(0, 5), (6, 3), (10, 4), (16, 5), (22, 5)]
    new.bass = {k: [(s + b, ln, lp.low(d if s < 16 else first[-1][2]), None) for b in (0, 32) for s, ln in spots] for k in ("main", "switch", "jump")}
    new.bass["sub"] = lp.bass["sub"]
    return new
