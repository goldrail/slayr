"""Slayr's melodic side, built the way "Love Blur" (made with waera) is built: warm and clean instead of gritty.

What's borrowed is the method: 150 BPM, one chord a bar on the 4 5 3 6 pattern half of J-pop uses, short piano, pops and
xylophone all playing one busy tune, held piano and strings when it calms down, and a breakbeat. The tune is new every time.
"""
import numpy as np
from .loop import Loop, STEPS
from .songs import Beat, part, section

MAJOR = (0, 2, 4, 5, 7, 9, 11)
ROW = (3, 4, 2, 5)                                       # 4 5 3 6, counted from 0
PENTA = (0, 1, 2, 4, 5)
CELLS = [(0, 2, 4, 7, 8, 10, 12, 14), (0, 3, 4, 6, 8, 11, 12, 14), (2, 3, 4, 6, 8, 10, 13, 14), (0, 2, 3, 4, 7, 10, 12, 14),
         (0, 2, 5, 6, 8, 10, 11, 12), (0, 3, 6, 8, 10, 12, 13, 14)]


def write_tune(rng, tries=4000):
    """Four bars, A B A C. Mostly steps on the five note scale, chord notes on the strong beats, one high point in bar three."""
    best = None
    for _ in range(tries):
        a, b = (CELLS[int(i)] for i in rng.choice(len(CELLS), size=2, replace=False))
        k, notes = int(rng.integers(5, 9)), []                                # k counts up the five note scale
        first = []
        for bar, cell in enumerate((a, b, a, b)):
            for j, s in enumerate(cell):
                if bar == 2 and j < 4:
                    k = first[j]
                elif notes:
                    k = int(np.clip(k + rng.choice([-2, -1, 0, 1, 2, 3], p=[.12, .3, .1, .3, .13, .05]), 3, 12))
                if bar == 0:
                    first.append(k)
                notes.append((16 * bar + s, 7 * (k // 5) + PENTA[k % 5]))
        d = np.array([x for _, x in notes])
        strong = [(x - ROW[s // 16]) % 7 in (0, 2, 4, 6) for s, x in notes if s % 8 == 0]
        jumps = np.abs(np.diff(d))
        pts = 3 * np.mean(strong or [0]) + 1.5 * np.mean((jumps > 0) & (jumps <= 3)) - 2 * np.mean(jumps == 0)
        pts += 1.2 * (np.sum(d == d.max()) <= 2) + (32 <= notes[int(d.argmax())][0] < 48) + (notes[-1][1] % 7 in (0, 4)) + .8 * (6 <= np.ptp(d) <= 11)
        pts += .8 * (2 <= np.sum(jumps >= 4) <= 5) + rng.normal(0, .1)
        if best is None or pts > best[0]:
            best = (pts, notes)
    return best[1]


# Where the 808 hits over two bars: (step, length, move). Step 8 of each bar stays empty so the clap lands alone.
# "up" slides an octave, "next" slides into the following chord, a number shifts the note.
PATTERNS = [
    ([(0, 2.8, 0), (3, 4.4, 0), (10, 2.6, 0), (13, 2.6, "next")], [(0, 5.6, 0), (6, 1.8, 0), (11, 1.8, 0), (13, 2.8, "up")]),
    ([(0, 5.5, 0), (6, 1.8, 0), (10, 5.4, 0)], [(0, 2.8, 0), (3, 2.6, 0), (6, 1.8, 0), (10, 2.8, 0), (14, 1.8, "next")]),
    ([(0, 3.6, 0), (4, 3.4, 0), (11, 4.6, 0)], [(0, 1.8, 0), (2, 5, 0), (10, 1.8, 0), (12, 3.6, "up")]),
    ([(0, 6.6, 0), (10, 1.6, 0), (12, 3.6, "next")], [(0, 2.8, 0), (3, 4.4, 0), (11, 1.8, 0), (13, 1.3, 0), (14.5, 1.4, 12)]),
]


def write_808(low, k):
    """`main` for the first drop, `jump` is a second pattern so the next hook hits differently, `verse` leaves the most room."""
    def line(pattern, keep=lambda s: True):
        out = []
        for i, m in enumerate(low):
            for s, ln, move in pattern[i % 2]:
                if keep(s):
                    up = m + 12
                    slide = {"up": up, "next": low[(i + 1) % 4]}.get(move)
                    note = m + move if isinstance(move, int) else m
                    out.append((16 * i + s, ln, note, slide))
        return out
    main = PATTERNS[k % len(PATTERNS)]
    verse = line(main, lambda s: s in (0, 3, 6, 10, 11))
    return {"main": line(main), "jump": line(PATTERNS[(k + 1) % len(PATTERNS)]), "verse": verse, "sub": [(16 * i, 13, m, None) for i, m in enumerate(low)]}


def write_loops(p, rng):
    lp = Loop(44 + p["root"], "melodic", [(16 * i, 16, d) for i, d in enumerate(ROW)], scale=MAJOR)
    tune = write_tune(rng)
    line = []
    for k, (s, d) in enumerate(tune):
        gap = (tune[k + 1][0] if k + 1 < len(tune) else STEPS) - s
        line.append((s, min(gap, 2) * .9, lp.note(d, 1) + (12 if lp.note(d, 1) < 62 else 0)))
    seat = lambda d: d - 7 if d >= 5 else d
    hits = [(0, (0, 4, 9)), (4, (6, 11)), (6, (4,)), (8, (4, 9)), (12, (6, 11)), (14, (7,))]        # a chord on every beat
    comp = [(16 * i + s, 1.7, lp.note(seat(d) + k, 1)) for i, d in enumerate(ROW) for s, ks in hits for k in ks]
    held = [(16 * i, 15.8, lp.note(seat(d) + k, o)) for i, d in enumerate(ROW) for k, o in ((0, 0), (4, 1), (6, 1), (9, 1), (8, 1), (11, 1))]
    top = [(16 * i + s, ln, lp.note(seat(d) + k, 2)) for i, d in enumerate(ROW) for s, ln, k in ((0, 7.5, 4), (8, 3.6, 6), (12, 3.6, (2, 4, 1, 2)[i]))]
    fall = [(16 * i + s, 1.8, lp.note(seat(d) + k, 2)) for i, d in enumerate(ROW) for s, k in ((2, 9), (4, 7), (6, 6), (10, 4), (14, 2))]
    low = [lp.low(d) for d in ROW]
    pinch = [(16 * i + s, ln, lp.low(d) + 12 + o) for i, d in enumerate(ROW) for s, ln, o in ((0, 7.5, 0), (8, 5.5, 12), (14, 1.8, 0))]
    lp.lead = line
    lp.custom = {"pops": line + comp, "keys": comp, "piano": comp + line, "xylo": line + [x for x in comp if x[0] % 4 == 0], "counter": fall,
                 "held": held, "strings": [(s, ln, m) for s, ln, m in held if m > 50] + [(16 * i, 15.8, lp.note(seat(d) + 9, 2)) for i, d in enumerate(ROW)],
                 "warm": held, "sing": top, "pinch": pinch}
    lp.custom["chops"] = [x for x in comp if x[0] % 16 in (0, 6, 12)]                       # verse: just enough chord to rap over
    lp.custom["answer"] = [x for x in line if 26 <= x[0] < 32 or x[0] >= 56]                # and the tune only fills the gaps between lines
    lp.bass = write_808(low, p.get("pattern", 0))
    bars = range(0, STEPS, 16)
    clap = [(b + 8, k, v) for b in bars for k, v in (("clap", 1), ("snare", .5))]
    eighth = [(s, "hat", .8 if s % 4 == 0 else .55) for s in range(0, STEPS, 2)]
    opens = [(b + s, "open", v) for b in bars for s, v in ((0, .9), (4, .8), (8, .9), (12, .8), (6, .5), (14, .5))]
    roll = [(60 + k * .5, "snare", .35 + .07 * k) for k in range(8)]
    four = [(s, "kick", .9) for s in range(0, STEPS, 4)]
    broken = [(b + s, k, v) for b in bars for s, k, v in ((0, "rkick", 1), (4, "rsnare", 1), (6, "rkick", .8), (7, "rsnare", .3), (9, "rsnare", .35), (10, "rkick", .9),
                                                             (12, "rsnare", 1), (14, "rkick", .7), (15, "rsnare", .4))] + [(s, "ropen" if s % 16 == 14 else "hat", .7) for s in range(0, STEPS, 2)]
    clap = [(b + 8, k, v) for b in bars for k, v in (("clap", 1.15), ("snare", .7))]
    hats = [(b + s, "hat", .85 if s % 4 == 0 else .55) for b in bars for s in range(0, 16, 2)]
    rolls = [(16 * i + s + k * g, "hat", .4 + .1 * k) for i, s, n, g in ((0, 14, 4, .5), (1, 6, 3, 2 / 3), (2, 10, 4, .5), (3, 4, 6, 1 / 3), (3, 12, 6, 2 / 3)) for k in range(n)]
    kick = [(s, "kick", 1) for s, *_ in lp.bass["main"]]
    kick2 = [(s, "kick", 1) for s, *_ in lp.bass["jump"]]
    light = [(s, "kick", .9) for s, *_ in lp.bass["verse"]]
    lift = [(b + 14, "open", .8) for b in bars] + [(b + 6, "open", .5) for b in (16, 48)]
    lp.drums = {"trap": kick + clap + hats + rolls, "full": kick + clap + hats + rolls + lift, "full 2": kick2 + clap + hats + rolls + lift,
                "verse": light + clap + hats, "verse 2": light + clap + hats + rolls, "four": four + clap + opens,
                "break": broken, "break and clap": broken + clap + opens, "ticks": opens, "eighths": eighth}
    return lp


def compose_melodic(p, seed):
    lp = write_loops(p, np.random.default_rng(seed))
    parts = {
        "pops": part("POPS", .8, ["wide"], cut=180), "piano": part("PIANO", .75, ["wide"], cut=140), "xylo": part("XYLO", .8, ["delay", "wide"], cut=300),
        "keys": part("EPIANO", .4, ["wide"], cut=200), "counter": part("SOFT", .4, ["delay", "wide"], cut=400),
        "held": part("PIANO", .8, ["wide"], cut=60), "strings": part("STRINGS", .6, ["wide"], cut=150), "warm": part("WARM", .55, ["wide"], cut=120),
        "sing": part("SOFT", .45, ["delay"], cut=300), "pinch": part("PINCH", .7, cut=90),
    }
    stack = "pops piano xylo keys"
    calm = "held strings warm"
    parts["chops"], parts["answer"] = part("PIANO", .8, ["wide"], cut=140), part("XYLO", .6, ["delay", "wide"], cut=300)
    hook, verse = f"{stack} strings", "chops warm"
    first = [section("intro", 8, stack, gain=.7), section("lift", 8, f"{stack} counter", drums=(None, "ticks"), gain=.72)]
    # laid out like a song somebody raps on: hook, long verse, hook, bridge, last hook
    sections = [
        *(first if p.get("form", "long") == "long" else first[:1]),
        section("breakdown", 8, f"{calm} sing", drums=("ticks", "break"), gain=.75, tension=True, hush=4),
        section("hook", 8, stack, hook, bass="main", drums=("trap", "full"), gain=1.0, hit=True),
        section("verse", 8, verse, f"{verse} answer", bass="verse", drums=("verse", "verse 2"), gain=.92, rap=True),
        section("verse 2", 8, f"{verse} answer", f"{verse} answer held", bass="main", drums=("verse 2", "trap"), gain=.94, rap=True, hush=4),
        section("hook 2", 8, hook, f"{hook} counter", bass="jump", drums=("full 2",), gain=1.0, hit=True),
        section("bridge", 8, f"{calm} xylo pinch", f"{calm} xylo pinch counter", drums=("break", "break and clap"), gain=.85, tension=True, hush=6),
        section("last hook", 8, f"{hook} counter", f"{hook} counter sing", bass="main", drums=("full",), gain=1.0, hit=True),
        section("outro", 4, "held strings xylo", gain=.7, ends=True),
    ]
    used = {x for s in sections for h in s["halves"] for x in h}
    return Beat(p["bpm"], p["tune"], {"A": lp}, {k: v for k, v in parts.items() if k in used}, sections)
