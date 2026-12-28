"""The idea a beat grows from: a key, a chord movement, a tune, and a feel. Everything else quotes this.

Positions are 16th-note steps and may be fractional, because the notes are deliberately played off the grid.
"""
from dataclasses import dataclass
import numpy as np

MODES = {"minor": (0, 2, 3, 5, 7, 8, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10), "harmonic": (0, 2, 3, 5, 7, 8, 11), "dorian": (0, 2, 3, 5, 7, 9, 10)}
CHORDS = {                                              # scale degree of each bar's chord, none leaning on a cheerful major I
    "minor": [(0, 0, 5, 5, 3, 3, 4, 4), (5, 6, 0, 0, 5, 6, 0, 2), (0, 5, 2, 6) * 2, (3, 3, 0, 0, 5, 5, 6, 4), (0, 0, 0, 0, 5, 5, 3, 6), (5, 4, 0, 0, 3, 4, 5, 5)],
    "phrygian": [(0, 0, 1, 0, 0, 0, 1, 6), (0, 1, 0, 1, 5, 5, 1, 1), (0, 0, 0, 1) * 2, (0, 0, 6, 1, 0, 0, 3, 1)],
    "harmonic": [(0, 0, 5, 4) * 2, (0, 3, 5, 4, 0, 5, 3, 4), (3, 3, 0, 0, 4, 4, 0, 0)],
    "dorian": [(0, 0, 3, 3, 0, 0, 6, 3), (0, 3, 0, 6) * 2, (0, 0, 0, 0, 3, 3, 6, 6)],
}
FORMS = ("AABA", "ABAC", "AAAB", "ABAB", "ABCA")


@dataclass
class Idea:
    root: int
    mode: str
    chords: tuple                                       # 8 bars
    hook: list                                          # (step, length, degree) over 8 bars
    push: np.ndarray                                    # how early or late each of 32 steps is played
    hats: tuple
    holes: tuple                                        # bars of every 8 where the 808 cuts out early

    def note(self, degree, octave=0):
        s = MODES[self.mode]
        return self.root + 12 * octave + s[degree % 7] + 12 * (degree // 7)

    def late(self, step):
        return max(0.0, step + self.push[int(step) % 32])

    def chord(self, bar, octave=1, size=4):
        """Stacked thirds, folded into one octave so chords move smoothly instead of jumping around."""
        notes = [self.note(self.chords[bar % 8] + 2 * k, octave) for k in range(size)]
        top = self.root + 12 * octave + 14
        return sorted({n - 12 if n > top else n for n in notes})

    def low(self, bar):
        return fold(self.note(self.chords[bar % 8]))


def fold(m):
    while m > 40:
        m -= 12
    while m < 28:
        m += 12
    return m


def _motif(rng, busy):
    weights = np.ones(32) * .6
    weights[::4] = 1.3
    weights[[3, 6, 11, 14, 19, 22, 27, 30]] = 1.5       # the pushes that make it bounce
    weights[28:] *= .35                                 # leave room to breathe at the end
    on = np.sort(rng.choice(32, size=busy, replace=False, p=weights / weights.sum()))
    d, out = int(rng.choice([0, 2, 4, 7])), []
    for i, s in enumerate(on):
        room = (on[i + 1] if i + 1 < len(on) else 32) - s
        out.append((int(s), float(min(room, rng.choice([1, 2, 3, 6]))), d))
        d += int(rng.choice([-4, -2, -1, -1, 0, 1, 1, 2, 3, 5], p=[.05, .13, .2, .07, .1, .12, .13, .1, .06, .04]))
        d = int(np.clip(d, -2, 10))
    return out


def _vary(m, rng):
    m = list(m)
    k = int(rng.integers(len(m) // 2, len(m)))
    return m[:k] + [(s, ln, d + int(rng.choice([-2, -1, 1, 2, 4]))) for s, ln, d in m[k:]]


def _score(hook, chords, rng):
    on = np.array([s for s, _, _ in hook])
    d = np.array([x for _, _, x in hook])
    tones = [(x - chords[int(s) // 16]) % 7 in (0, 2, 4) for s, _, x in hook if s % 8 == 0]
    jumps = np.abs(np.diff(d))
    held = sum(ln for _, ln, _ in hook) / 128
    pts = 2.5 * (np.mean(tones) if tones else 0) + 1.5 * np.mean(jumps <= 2) + (0.8 if (jumps >= 4).any() else 0)
    pts += 1.0 * (4 <= np.ptp(d) <= 9) + 1.0 * ((d == d.max()).sum() <= 4) - 3 * abs(held - .55) - 1.2 * np.mean(jumps == 0)
    return pts + .8 * np.mean(on % 4 != 0) + rng.normal(0, .25)


def new_idea(p, rng):
    mode = p["mode"]
    chords = CHORDS[mode][int(rng.integers(len(CHORDS[mode])))]
    best = None
    for _ in range(400):
        form = FORMS[int(rng.integers(len(FORMS)))]
        pieces = {"A": _motif(rng, int(rng.integers(4, 10)))}
        for x in "BC":
            pieces[x] = _vary(pieces["A"], rng) if rng.random() < .5 else _motif(rng, int(rng.integers(3, 10)))
        hook = [(s + 32 * k, ln, d) for k, x in enumerate(form) for s, ln, d in pieces[x]]
        pts = _score(hook, chords, rng)
        if best is None or pts > best[0]:
            best = (pts, hook)
    push = rng.uniform(-.28, .34, 32) * p["loose"]
    push[[0, 16]] = 0
    n = int(rng.integers(5, 12))
    hats = tuple(sorted({(k * 16) // n for k in range(n)} | {0}))
    holes = tuple(sorted(int(x) for x in rng.choice([1, 3, 5, 7], size=2, replace=False)))
    return Idea(42 + p["root"], mode, chords, best[1], push, hats, holes)
