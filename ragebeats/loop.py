"""Writes the loops a beat is made of, copying how Slayr and waera work on screen (not what they wrote).

Chords are either open voicings that roll in one note at a time and hold, or tall stabs on every beat with a gap.
On top sits one hook: a two bar phrase that repeats, so you remember it. The 808 follows the chord roots, retriggers,
and leaves holes. Everything is on the grid. Positions are 16th-note steps.
"""
from dataclasses import dataclass, field
import numpy as np

SCALE = (0, 2, 3, 5, 7, 8, 10)
DARK = (0, 1, 3, 5, 7, 8, 10)                           # one half step above home, the tense M8I sound
STEPS = 64                                              # 4 bars
ROWS = [(5, 6, 4), (5, 6, 0), (3, 4, 0), (0, 6, 5), (5, 4, 0), (3, 6, 0), (0, 5, 6)]       # scale degrees, dark by design
TIMES = [(16, 6, 10), (10, 6, 16), (12, 4, 16), (16, 10, 6), (6, 10, 16)]                  # how long each chord holds
STABS = [(5, 6, 5, 6, 0, 6, 0), (3, 4, 3, 4, 5, 6, 5), (0, 6, 0, 6, 5, 6, 5), (5, 4, 5, 4, 0, 2, 0)]
CELLS = [(0, 3, 6, 8, 12), (0, 2, 4, 6, 10, 12), (0, 3, 6, 10, 12, 14), (2, 3, 4, 6, 10, 14), (0, 6, 8, 10, 14),
         (0, 4, 6, 7, 8, 12), (0, 1, 2, 6, 8, 12), (0, 3, 4, 6, 10, 11, 12), (0, 2, 3, 6, 8, 11, 14)]


@dataclass
class Loop:
    root: int
    kind: str
    chords: list                                        # (step, length, degree)
    lead: list = field(default_factory=list)            # (step, length, midi)
    lead2: list = field(default_factory=list)
    top: list = field(default_factory=list)
    arp: list = field(default_factory=list)
    plug: list = field(default_factory=list)
    osc: list = field(default_factory=list)
    chop: list = field(default_factory=list)
    cluster: list = field(default_factory=list)
    leap: list = field(default_factory=list)
    drone: list = field(default_factory=list)
    scale: tuple = SCALE
    custom: dict = field(default_factory=dict)          # part name -> notes, when a style writes its own parts
    bass: dict = field(default_factory=dict)            # name -> [(step, length, midi, slide)]
    drums: dict = field(default_factory=dict)           # name -> [(step, sound, velocity)]

    def note(self, d, octave=0):
        return self.root + 12 * octave + self.scale[d % 7] + 12 * (d // 7)

    def seat(self, d):
        """Chords stay close together: high roots drop an octave."""
        return d - 7 if d >= 4 else d

    def at(self, s):
        return next((x for x in reversed(self.chords) if x[0] <= s), self.chords[0])

    def voicing(self):
        out = []
        for s, ln, d in self.chords:
            d = self.seat(d)
            if self.kind == "stab":
                out += [(s, ln, self.note(d + k, 1)) for k in (0, 2, 4, 7, 9, 11, 14)]
            else:                                                      # root and fifth first, then the colour rolls in and holds
                enter = [(0, 0), (4, 0), (9, 0), (11, 3), (13, 6), (16, 9)]
                out += [(s + w, ln - w, self.note(d + k, 1)) for k, w in enter if ln - w >= 2]
        return out

    def thin(self):
        return [(s, ln, self.note(self.seat(d) + k, 1)) for s, ln, d in self.chords for k in (7, 9, 11)]

    def low(self, d):
        m = self.note(d)
        while m > 41:
            m -= 12
        while m < 30:
            m += 12
        return m


def write_chords(kind, rng):
    if kind == "stab":
        row = STABS[int(rng.integers(len(STABS)))]
        two = [(4 * k, 3.6, d) for k, d in enumerate(row)]
        last = two[:-1] + [(24, 3.6, row[-1]), (28, 3.6, row[-1] - 1 if row[-1] else 4)]   # the last chord drops as a turnaround
        return two + [(s + 32, ln, d) for s, ln, d in last]
    row, times = ROWS[int(rng.integers(len(ROWS)))], TIMES[int(rng.integers(len(TIMES)))]
    starts = (0, times[0], times[0] + times[1])
    two = [(s, ln, d) for s, ln, d in zip(starts, times, row)]
    return two + [(s + 32, ln, d) for s, ln, d in two]


def write_hook(rng, lp, tries=1500):
    """Two bars. Bar two starts like bar one and ends somewhere restful. Many are drafted and the most singable one wins."""
    best = None
    for _ in range(tries):
        a, b = (CELLS[int(i)] for i in rng.integers(len(CELLS), size=2))
        home = int(rng.choice([7, 9, 11]))
        moves = rng.choice([-4, -3, -2, -1, 0, 1, 2, 3, 4, 5], size=12, p=[.04, .06, .12, .24, .1, .2, .1, .07, .04, .03])
        d, one = home + int(rng.choice([0, 0, 2, 4, -3])), []
        for s, m in zip(a, moves):
            one.append((s, d))
            d = int(np.clip(d + m, 5, 15))
        head = [(s + 16, x) for s, x in one if s < 8]
        tail, d = [], head[-1][1] if head else one[-1][1]
        for s, m in zip([s for s in b if s >= 8], moves[7:]):
            d = int(np.clip(d + m, 5, 15))
            tail.append((s + 16, d))
        if not head or not tail:
            continue
        tail[-1] = (tail[-1][0], home)
        notes = one + head + tail
        deg = np.array([x for _, x in notes])
        jumps = np.abs(np.diff(deg))
        strong = [(x - lp.at(s)[2]) % 7 in (0, 2, 4, 6) for s, x in notes if s % 4 == 0]
        pts = 3 * np.mean(strong or [0]) + 2.5 * min(np.mean(deg == home), .35) / .35 + 1.5 * np.mean(jumps <= 2)
        pts += .8 * (1 <= np.sum(jumps >= 3) <= 3) + .8 * (np.sum(deg == deg.max()) <= 3) + .8 * (5 <= np.ptp(deg) <= 8)
        pts -= .5 * max(0, abs(len(notes) - 12) - 2) + 1.5 * np.mean(jumps == 0) + 2 * (np.ptp(deg) < 4)
        pts += rng.normal(0, .15)
        if best is None or pts > best[0]:
            best = (pts, notes, home)
    return best[1], best[2]


def write_run(rng, lp, tries=1500):
    """A hook that never stops moving: eighth notes in groups of 3, 3 and 2. The first note of each group is the tune, the
    notes after it are the same little answer every time. This is what makes a 150 BPM song feel fast."""
    best = None
    for _ in range(tries):
        home = int(rng.choice([9, 11]))
        answer = [(0, -1, 0), (0, -1, -2), (0, -3, -4), (0, -1, -4), (0, 1, 0), (0, -2, -1)][int(rng.integers(6))]
        moves = rng.choice([-3, -2, -1, 0, 1, 2, 3], size=5, p=[.06, .13, .24, .2, .2, .12, .05])
        tops = np.clip(home + np.concatenate([[0], np.cumsum(moves)]), 6, 14)
        rests = set(rng.choice([4, 7, 10, 12], size=int(rng.integers(1, 3)), replace=False).tolist())
        notes, k = [], 0
        for size, top in zip((3, 3, 2, 3, 3), tops):
            notes += [(2 * (k + j), int(top + answer[j])) for j in range(size) if k + j not in rests]
            k += size
        notes += [(28, home + 2), (30, home)] if rng.random() < .5 else [(28, home - 1), (30, home)]
        strong = [(t - lp.at(2 * g)[2]) % 7 in (0, 2, 4, 6) for g, t in zip((0, 3, 6, 8, 11), tops)]
        jumps = np.abs(np.diff(tops))
        pts = 3 * np.mean(strong) + (np.sum(tops == tops.max()) <= 2) + 1.2 * (3 <= np.ptp(tops) <= 6) + (np.mean(jumps <= 2) > .6)
        pts += .8 * (tops[3] == tops[0]) - 1.5 * np.mean(jumps == 0) + rng.normal(0, .3)
        if best is None or pts > best[0]:
            best = (pts, notes, home)
    return best[1], best[2]


def _sing(lp, notes, end=32):
    out = []
    for k, (s, d) in enumerate(notes):
        gap = (notes[k + 1][0] if k + 1 < len(notes) else end) - s
        out.append((s, max(.8, min(gap - .2, 7)), lp.note(d, 1)))
    return out


def write_drums(hits, rng, p):
    """Read off Slayr's channel rack: clap and snare together on the three, a quick double clap, snare rolls at the end
    of a phrase, hats with bounce, a ting, and one open hat a bar. No crashes everywhere, no four on the floor."""
    bars = [16 * b for b in range(4)]
    clap = [(b + 8, k, v) for b in bars for k, v in (("clap", 1), ("snare", .8))]
    double = [(s, "clap", .55) for s in (16, 17, 48, 49)]
    roll = [(s + k * .5, "snare", .4 + .08 * k) for s in ((28, 60) if p["bounce"] else (54, 60)) for k in range(4)]
    eighths = [(s, "hat", .8 if s % 4 == 0 else .5) for s in range(0, STEPS, 2)]
    skip = [(b + s, "hat", v) for b in bars for s, v in ((0, .8), (3, .6), (4, .5), (6, .8), (8, .6), (10, .8), (11, .5), (14, .7))]
    tight = [(s + k * .5, "hat", .3 + .08 * k) for s in (30, 46, 62) for k in range(4)]
    follow = [(s, "hat", .8 if s in hits else .5) for s in sorted({x + e for x in hits for e in (0, 2, 3)}) if s < STEPS]
    ting = [(b + s, "perc", v) for b in bars for s, v in ((3, .6), (11, .8), (14, .5))]
    opens = [(b + p["open_at"], "open", .7) for b in bars]
    kick = [(s, "kick", .7) for s in hits]
    odd = [(b + s, k, v) for b in (0, 32) for s, k, v in ((6, "sn2", .55), (14, "sn3", .5), (19, "sn2", .45), (27, "sn3", .6), (30, "sn2", .5))]
    push = [(b + s, k, v) for b in bars for s in (4, 12) for k, v in (("clap", 1), ("snare", .7))]
    return {
        "groove": kick + clap + eighths + roll, "bounce": kick + clap + double + skip + ting + odd,
        "follow": kick + clap + follow + roll + ting + odd, "full": kick + clap + double + eighths + tight + roll + ting + opens + odd,
        "double": kick + push + eighths + tight + roll + opens + ting,          # claps twice as often: the fast version
        "light": [(b + 8, "clap", .7) for b in bars] + skip, "hats": skip,
    }


def write_loop(p, rng, kind):
    lp = Loop(45 + p["root"], kind, write_chords(kind, rng), scale=DARK if p["mode"] == "dark" else SCALE)
    hook, home = (write_run if p["hook"] == "run" else write_hook)(rng, lp)
    turn = [x for x in hook if x[0] < 24] + [(24, home + 2), (26, home + 4), (28, home + 2 + int(rng.integers(3)))]
    one = _sing(lp, hook)
    late = lambda notes: [(s + 32, ln, m) for s, ln, m in notes]
    lp.lead, lp.lead2 = one + late(one), one + late(_sing(lp, turn))
    # a second line up high that mostly sits on one note while the chords move under it
    cell = CELLS[int(rng.integers(len(CELLS)))]
    line = [(s + b, home + (0, 1, 0, 2, 0, -1, 0)[k % 7]) for b in (0, 16) for k, s in enumerate(cell)]
    lp.top = [(s, 1.2, m + 12 if m <= 84 else m) for s, _, m in _sing(lp, line)]
    lp.top += late(lp.top)
    climb = [[0, 4, 7, 9, 11, 9, 7, 4], [0, 4, 9, 11, 14, 11, 9, 4], [0, 7, 4, 9, 7, 11, 9, 14]][int(rng.integers(3))]
    for s in range(STEPS):
        lp.arp.append((s, .8, lp.note(lp.seat(lp.at(s)[2]) + climb[s % 8], 2)))
    dots = [b + s for b in range(0, STEPS, 16) for s in (0, 3, 6, 9, 12, 14)]
    lp.plug = [(s, 1.2, lp.note(lp.seat(lp.at(s)[2]) + (7, 9, 11, 9, 7, 11)[k % 6], 1)) for k, s in enumerate(dots)]
    lp.osc = [(s, 3 if s % 32 < 28 else 2, lp.low(lp.at(s)[2]) + 12) for s in range(0, STEPS, 4) if s % 32 < 30]

    # the same chords, chopped short with holes in them, so the middle of the mix moves instead of humming
    mask = [(0, 3, 6, 10, 12), (0, 2, 6, 8, 11, 14), (0, 3, 4, 6, 10, 14), (0, 2, 3, 6, 10, 12), (0, 4, 6, 10, 11, 14)][int(rng.integers(5))]
    hits = [b + s for b in range(0, STEPS, 16) for s in mask if (b + s) % 32 < 28]
    lp.chop = [(s, 1.5, lp.note(lp.seat(lp.at(s)[2]) + k, 1)) for s in hits for k in (0, 4, 7, 9, 11)]
    # two clashing little chords that flip back and forth, and a fast line that jumps octaves
    one_, two_ = (7, 11, 13), (8, 11, 14)
    flips = [bool(x) for x in rng.integers(2, size=16)]
    lp.cluster = [(2 * k + b, .8, lp.note(d, 1)) for b in (0, 32) for k in range(16) if k not in (7, 13) for d in (one_ if flips[k] else two_)]
    jumps = [int(x) for x in rng.choice([0, 4, 7, 9, 11, 14, 16], size=8)]
    lp.leap = [(s, .8, lp.note(lp.seat(lp.at(s)[2]) + jumps[(s * 3 // 2) % 8], 1)) for s in range(STEPS) if s % 16 not in (5, 11)]
    lp.drone = [(s, 3.7, lp.note(0, 1)) for s in range(0, STEPS, 4)] + [(s, 3.7, lp.note(1, 1)) for s in range(8, STEPS, 16)]

    # 808: hit with the chord, hit again inside it, then get out of the way
    rest = int(rng.choice([24, 26, 28]))
    again = [(6, 10), (3, 6), (6, 12), (8,)][int(rng.integers(4))]
    marks = sorted({s for s, *_ in lp.chords} | {c + a for c, ln, _ in lp.chords for a in again if ln > a + 2} if kind != "stab" else {s for s, *_ in lp.chords})
    marks = [s for s in marks if s % 32 < rest]

    def line808(marks):
        ends = marks[1:] + [STEPS]
        return [(s, max(1, min(e, s // 32 * 32 + rest) - s - .5), lp.low(lp.at(s)[2]), None) for s, e in zip(marks, ends)]
    main = line808(marks)
    jump = [(s, ln, m, m + 12 if k % 5 == 4 and m <= 41 and ln >= 2 else None) for k, (s, ln, m, _) in enumerate(line808(
        [b + s for b in (0, 32) for s in ((0, 3, 6, 14, 16, 22), (0, 6, 10, 16, 19, 22), (0, 4, 7, 16, 20, 23))[int(rng.integers(3))] if s < rest]))]
    lp.bass = {"main": main, "jump": jump, "sub": line808([0, 16, 32, 48])}
    lp.drums = write_drums([s for s, *_ in main], rng, p)
    return lp
