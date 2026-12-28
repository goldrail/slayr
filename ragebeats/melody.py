"""Writes the hook. It drafts a few hundred short melodies, scores each one on what makes
a tune easy to remember, and keeps the best. Notes are (step, length, scale degree)."""
import numpy as np

RHYTHMS = [   # one-bar motifs with room to breathe
    [(0, 3), (3, 3), (6, 4), (10, 6)],
    [(0, 2), (2, 2), (4, 4), (8, 2), (10, 6)],
    [(0, 6), (6, 2), (8, 6)],
    [(0, 3), (3, 1), (4, 4), (8, 3), (11, 5)],
    [(2, 2), (4, 2), (6, 4), (12, 4)],
    [(0, 4), (4, 2), (6, 6), (14, 2)],
]
ENDINGS = [[(0, 4), (4, 4), (8, 8)], [(0, 3), (3, 3), (6, 10)], [(0, 2), (2, 2), (4, 12)]]
CHORD = (0, 2, 4)


def in_chord(d, chord):
    return (d - chord) % 7 in CHORD


def near_chord(d, chord):
    return min((d + k for k in (0, 1, -1, 2)), key=lambda x: (not in_chord(x, chord), abs(x - d)))


def draft(rng, prog, rhythm):
    contour = [0]
    for _ in rhythm[1:]:
        contour.append(contour[-1] + int(rng.choice([-3, -2, -1, 0, 1, 2, 3, 4], p=[.04, .12, .24, .12, .24, .12, .07, .05])))
    start = int(rng.integers(5, 10))

    def motif(chord, base):
        out = []
        for (s, ln), c in zip(rhythm, contour):
            d = base + c
            if s % 8 == 0 or ln >= 4:
                d = near_chord(d, chord)
            out.append((s, ln, d))
        return out

    one = motif(prog[0], start)
    answer = motif(prog[1], start + int(rng.choice([-2, -1, 0, 1])))
    again = [(s, ln, near_chord(d, prog[2]) if s % 8 == 0 or ln >= 4 else d) for s, ln, d in one]
    ending = ENDINGS[int(rng.integers(len(ENDINGS)))]
    d, last = again[-1][2], []
    for i, (s, ln) in enumerate(ending):
        d = near_chord(d + int(rng.choice([-2, -1, 1, 2])), prog[3])
        last.append((s, ln, d))
    return [one, answer, again, last]


def catchiness(bars, prog):
    notes = [(s, ln, d, c) for bar, c in zip(bars, prog) for s, ln, d in bar]
    ds = [n[2] for n in notes]
    moves = np.abs(np.diff(ds))
    span = max(ds) - min(ds)
    score = 3.0 * np.mean([in_chord(d, c) for s, ln, d, c in notes if s % 8 == 0 or ln >= 4])
    score += 2.0 * np.mean(moves <= 2)                          # mostly steps
    score += 1.2 * (1 <= np.sum(moves >= 3) <= 3)               # with a leap or two to remember
    score += 1.5 * (4 <= span <= 8)                             # singable range
    score += 1.0 * (ds.count(max(ds)) <= 2)                     # one clear high point
    score -= 1.5 * np.mean(moves == 0)                          # not one note over and over
    score -= 2.0 * np.any(moves > 5)
    score += 0.8 * ((bars[3][-1][2] - prog[3]) % 7 in (0, 2))   # lands somewhere settled
    score += 1.5 * np.mean([a[2] - b[2] == bars[0][0][2] - bars[2][0][2] for a, b in zip(bars[0], bars[2])])
    return score


def write_hook(rng, prog, shape, tries=400):
    rhythm = RHYTHMS[shape % len(RHYTHMS)]
    drafts = [draft(rng, prog, rhythm) for _ in range(tries)]
    best = max(drafts, key=lambda m: catchiness(m, prog) + 0.15 * rng.random())
    top = max(d for bar in best for _, _, d in bar)
    drop = 7 if top > 13 else 0
    return [[(s, ln, d - drop) for s, ln, d in bar] for bar in best]


def dance(hook, prog, how, rng):
    """The same tune, dressed up. The main notes stay put, so it is always recognisable."""
    out = []
    for b, (bar, chord) in enumerate(zip(hook, prog)):
        notes = []
        for i, (s, ln, d) in enumerate(bar):
            if how >= 1 and ln >= 4 and (i + b) % 2:            # answer long notes with a turn
                notes += [(s, ln - 2, d), (s + ln - 2, 1, d + 1), (s + ln - 1, 1, d)]
            elif how >= 2 and ln == 3:                          # quick grace run into the next note
                notes += [(s, 2, d), (s + 2, 1, d + 2)]
            elif how >= 3 and i == len(bar) - 1 and b in (1, 3) and ln >= 6:
                notes += [(s, ln - 4, d)] + [(s + ln - 4 + k, 1, d + k) for k in range(4)]
            else:
                notes.append((s, ln, d))
        out.append(notes)
    return out


def write_reply(rng, prog, hook):
    """The part that dances around the hook: it only speaks while the hook holds or rests."""
    out, prev = [], hook[0][0][2] - 5
    for bar, chord in zip(hook, prog):
        gaps = []
        ends = [(s, ln) for s, ln, _ in bar] + [(16, 0)]
        if ends[0][0] >= 2:
            gaps.append((0, ends[0][0]))
        for (s, ln), (nxt, _) in zip(ends, ends[1:]):
            if nxt - s >= 4:
                gaps.append((s + 2, nxt))
        notes = []
        for a, b in gaps:
            up = 1 if rng.random() < 0.6 else -1
            d = near_chord(prev, chord)
            for k, s in enumerate(range(a, min(b, a + 6))):
                notes.append((s, 1, d + up * k if k < 3 else d + up * (4 - k)))
            prev = min(max(notes[-1][2], hook[0][0][2] - 8), hook[0][0][2] - 2)
        out.append(notes)
    return out


def write_808_story(rng, low, fifth, groove, slide_ok=True):
    """Four versions of the 808 line, from plain to wild. Rests matter as much as notes."""
    plain = [[(0, 7, n, None)] + ([(10, 4, n, None)] if b % 2 else []) for b, n in enumerate(low)]
    groove1, groove2, wild = [], [], []
    for b, (n, f, steps) in enumerate(zip(low, fifth, groove)):
        ends = steps[1:] + [16]
        base = [(s, min(e - s, 5), n, None) for s, e in zip(steps, ends)]
        groove1.append(base)
        g = [list(x) for x in base]
        g[-1][2] = n + f
        if b in (1, 3) and g[0][1] >= 3:
            g[0][3] = n + 12
        groove2.append([tuple(x) for x in g])
        w = [tuple(x) for x in g]
        if b == 3:                                              # last bar: triplet run, then silence
            w = [x for x in w if x[0] < 8] + [(8 + k * 4 / 3, 1.1, n + (0, 12, f)[k % 3], None) for k in range(4)]
        elif b == 1:
            w = [x for x in w if x[0] < 10] + [(10, 2, n + 12, n), (13, 1, n, None), (14, 2, n + f, n)]
        wild.append(w)
    return [plain, groove1, groove2, wild]
