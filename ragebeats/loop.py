"""Writes the loop a beat is made of, the way it's done on Slayr's own production streams.

One short loop, everything on the grid: tall stacked chords, a lead simple enough to sing, one rising arp,
an 808 that follows the chords and then shuts up, straight hats. Positions are 16th-note steps.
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


def _chords(p, rng):
    if p["motion"] == "swap":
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


def write_loop(p, rng):
    lp = Loop(45 + p["root"], _chords(p, rng), [], [], {}, {})
    lp.lead = [(s, ln, lp.note(d, 2)) for s, ln, d in _lead(rng, lp.chords)]
    # rising arp over the chord of the moment
    climb = [0, 2, 4, 7, 9, 11, 14, 16]
    for s in range(STEPS):
        at = next((x for x in reversed(lp.chords) if x[0] <= s < x[0] + x[1] + .5), None)
        if at:
            m = lp.note(at[2] + climb[s % 8], 2)
            lp.arp.append((s, .8, m - 12 if m > 100 else m))

    # 808: one hit per chord change (or per beat), then silence at the end of every two bars
    rest = int(rng.choice([26, 28]))
    hits = [(s, d) for s, _, d in lp.chords if s % 32 < rest]
    if p["motion"] == "long":                                      # keep it driving between held chords
        hits += [(s, next(d for a, _, d in reversed(lp.chords) if a <= s)) for s in (12, 44) if all(abs(s - h) >= 4 for h, _ in hits)]
        hits.sort()
    main = []
    for k, (s, d) in enumerate(hits):
        end = min(hits[k + 1][0] if k + 1 < len(hits) else STEPS, s // 32 * 32 + rest)
        main.append((s, max(1, end - s - .7), lp.low(d), None))    # a gap before the next hit keeps it punchy
    switch = []
    for k, (s, ln, m, _) in enumerate(main):
        if s % 32 >= 16 and ln >= 2.5:
            switch += [(s, ln / 2, m, None), (s + ln / 2 // .5 * .5, ln / 2 - .3, m + 12, None)]
        else:
            switch.append((s, ln, m, m + 12 if k == len(main) - 1 else None))
    lp.bass = {"main": main, "switch": switch}

    hats = [(s, "hat", .8 if s % 4 == 0 else .55) for s in range(0, STEPS, 2)]
    hats = [h for h in hats if h[0] not in (60, 62)] + [(60 + k * .5, "hat", .4 + .06 * k) for k in range(6)]
    clap = [(b * 16 + 8, "clap", 1) for b in range(4)] + [(b * 16 + 8, "snare", .7) for b in range(4)]
    bounce = [(14, "clap", .6), (18, "clap", .6), (46, "clap", .6), (50, "clap", .6)] if p["bounce"] else [(29, "snare", .5), (61, "snare", .5)]
    opens = [(b * 16 + p["open_at"], "open", .6) for b in range(4)]
    kick = [(s, "kick", .8) for s, _, _, _ in main if s % 8 == 0]
    fast = [(s, "kick", 1) for s in range(0, STEPS, 4) if s % 32 < 28] + [(b * 16 + s, "rsnare", 1) for b in range(4) for s in (4, 12)]
    fast += [(b * 16 + s, "clap", .8) for b in range(4) for s in (4, 12)] + [(s, "open", .55) for s in range(2, STEPS, 4)] + [(0, "crash", .7), (32, "crash", .5)]
    lp.drums = {"groove": kick + clap + bounce + hats + opens, "light": clap + hats, "fast": fast + hats}
    return lp
