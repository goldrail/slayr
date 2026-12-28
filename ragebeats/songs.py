"""Plans and writes a whole beat. There is no song template here.

A beat is a journey through scenes. Each scene is a different thing a beat can do with the same tune: play
it alone on piano, bury it under rage drums, hand it to two guitars, turn it into a club record. The planner
drafts thousands of journeys, throws out the shapeless ones, and keeps the one least like any beat before it.
"""
from dataclasses import dataclass, field
import numpy as np
from .melody import new_idea

# name: (energy 0-3, plays the tune, is a genre break)
SCENES = {
    "alone": (0, True, False), "swell": (0, True, False), "ghosts": (0, True, False),
    "bare": (1, False, False), "panned": (1, True, False), "rise": (1, True, False),
    "rage": (2, False, False), "hook": (3, True, False), "siren": (2, False, False), "chant": (2, False, False), "stripped": (2, True, False),
    "metal": (3, False, True), "duel": (3, True, True), "club": (3, True, True), "wobble": (3, False, True), "breaks": (3, True, True), "bounce": (2, True, True),
}
EXITS = ("cut", "hush", "tape", "stutter", "scream", "fill")


def shapeless(plan):
    kinds = [k for k, _ in plan]
    energy = np.array([SCENES[k][0] for k in kinds])
    bars = np.array([b for _, b in plan])
    if not 50 <= bars.sum() <= 70 or any(a == b for a, b in zip(kinds, kinds[1:])) or max(kinds.count(k) for k in kinds) > 2:
        return True
    breaks = {k for k in kinds if SCENES[k][2]}
    tune = sum(SCENES[k][1] for k in kinds)
    loud = bars[energy >= 2].sum() / bars.sum()
    first = bars[: int(np.argmax(energy >= 2))].sum()
    late = energy[len(energy) // 2:]
    return (not 1 <= len(breaks) <= 2 or tune < 3 or not .52 <= loud <= .8 or first > 16 or late.max() < 3 or kinds.count("rise") > 1
            or "rise" in (kinds[0], kinds[-1]) or not (energy[2:-1] <= 1).any() or not {"rage", "hook", "stripped"} & set(kinds)
            or any(a == "rise" and SCENES[b][0] < 2 for a, b in zip(kinds, kinds[1:])))


def timeline(plan):
    return [k for k, b in plan for _ in range(b)]


def distance(a, b):
    """0 = same journey, 1 = nothing in common: what happens when, which scenes are used, how it opens and ends."""
    x, y = timeline(a), timeline(b)
    n = max(len(x), len(y))
    when = sum(i >= min(len(x), len(y)) or x[i] != y[i] for i in range(n)) / n
    sa, sb = set(x), set(y)
    return .4 * when + .4 * (1 - len(sa & sb) / len(sa | sb)) + .1 * (x[0] != y[0]) + .1 * (x[-1] != y[-1])


def plan_journey(rng, earlier=(), taste=None, drafts=4000):
    taste = taste or {}
    names = list(SCENES)
    w = np.array([taste.get(k, 1.0) for k in names])
    best = None
    for _ in range(drafts):
        k = int(rng.integers(8, 13))
        plan = [(names[i], int(rng.choice([4, 4, 8, 8, 2] if SCENES[names[i]][0] != 1 else [4, 4, 2]))) for i in rng.choice(len(names), size=k, p=w / w.sum())]
        if shapeless(plan):
            continue
        new = min((distance(plan, e) for e in earlier), default=1)
        score = new + .15 * np.mean([taste.get(k, 1.0) for k, _ in plan]) + rng.normal(0, .02)
        if best is None or score > best[0]:
            best = (score, plan)
    return best[1]


@dataclass
class Beat:
    bpm: int
    tune: float
    idea: object
    parts: dict
    scenes: list = field(default_factory=list)          # dict(kind, start, bars, notes={part: [...]}, bass, drums, key, enter, exit)

    @property
    def steps(self):
        return sum(s["bars"] for s in self.scenes) * 16


def part(role, level, fx=(), pan=0.0, cut=200, drive=4):
    return dict(role=role, level=level, fx=tuple(fx), pan=pan, cut=cut, drive=drive)


def make_parts(p, rng):
    """The band. Which instrument owns the tune, and how things are treated, is different every time."""
    flip = float(rng.choice([-1, 1]))
    some = lambda *x: [f for f in x if rng.random() < .55]
    return {
        "own": part(p["signature"], 1.0, some("delay"), cut=180, drive=0 if p["signature"].isupper() else 6),
        "hook": part("lead", 1.0, ["squash"] + some("delay"), cut=250, drive=float(rng.uniform(4, 10))),
        "stabs": part("saw", .75, ["squash"] + some("phaser"), cut=170, drive=float(rng.uniform(7, 14))),
        "wide": part("saw", .4, ["squash"], pan=.3 * flip, cut=350, drive=8),
        "pulse": part("pulse", .55, some("gate"), cut=110, drive=9),
        "riff": part("lead", .95, ["squash"] + some("delay"), cut=200, drive=float(rng.uniform(6, 12))),
        "left": part("pluck", .75, some("delay"), pan=-.85, cut=300, drive=5),
        "right": part("pluck", .75, some("delay", "gate2"), pan=.85, cut=300, drive=5),
        "answer": part("pluck", .5, ["delay"], pan=.45 * flip, cut=500, drive=5),
        "siren": part("lead", .7, ["delay"], pan=-.2 * flip, cut=500, drive=3),
        "pad": part("pad", .45, some("phaser"), cut=220, drive=3),
        "growl": part("pulse", 1.0, ["growl", "squash"], cut=110, drive=16),
        "grit": part("noise", .2, ["gate2"], pan=-.3 * flip, cut=700),
        "chop": part("CHOP", .55, ["delay"], pan=.2 * flip, cut=350, drive=5),
        "chug": part("GUITAR", .95, cut=80, drive=0),
        "solo1": part("GUITAR_LEAD", .75, ["delay"], pan=-.5, cut=300, drive=0),
        "solo2": part("GUITAR_LEAD", .75, ["delay"], pan=.5, cut=300, drive=0),
    }


# ---- pieces scenes are built from -------------------------------------------

def crop(notes, a, b):
    return [(n[0] - a, *n[1:]) for n in notes if a <= n[0] < b]


class Writer:
    def __init__(self, idea, rng):
        self.i, self.rng = idea, rng

    def tune(self, bars, at=0, octave=2, third=0, stretch=1, long=1.0):
        out = [(s * stretch, ln * stretch * long, self.i.note(d + third, octave)) for s, ln, d in self.i.hook]
        out = [(self.i.late(s) if stretch == 1 else s, ln, m) for s, ln, m in out + [(s + 128 * stretch, ln, m) for s, ln, m in out]]
        return crop(out, at * 16, (at + bars) * 16)

    def onsets(self, bar):
        """Where the tune lands in this bar, thinned out: the 808 and guitars follow it."""
        hits = [0]
        for s in sorted({int(s) % 16 for s, _, _ in self.i.hook if int(s) // 16 == bar % 8}):
            if s - hits[-1] >= 3:
                hits.append(s)
        return hits[:5]

    def stabs(self, bars, octave=1, size=4, thin=False):
        out = []
        for b in range(bars):
            hits = self.onsets(b)[: 2 if thin else 5]
            for k, s in enumerate(hits):
                gap = (hits[k + 1] if k + 1 < len(hits) else 16) - s
                out += [(b * 16 + self.i.late(s), min(gap - .5, 3 if b % 2 else 2), m) for m in self.i.chord(b, octave, size)]
        return out

    def pads(self, bars):
        return [(b * 16, 15.8, m) for b in range(bars) for m in self.i.chord(b, 1)]

    def gaps(self, bars, octave=3):
        """Little replies, only where the tune is resting."""
        busy = {int(s + k) % 128 for s, ln, _ in self.i.hook for k in range(int(np.ceil(ln)))}
        out = []
        for b in range(bars):
            free = [s for s in range(16) if b * 16 + s not in busy and b * 16 + s - 1 not in busy]
            for s in free[1::2][:4]:
                out.append((b * 16 + self.i.late(s), 1, self.i.note(self.i.chords[b % 8] + int(self.rng.choice([0, 2, 4, 7])), octave - 1)))
        return out

    def riff(self, bars):
        """Two neighbouring notes against the root, thrown across octaves."""
        a = int(self.rng.choice([1, 2, 5]))
        n = int(self.rng.integers(5, 9))
        on = sorted(int(x) for x in self.rng.choice(np.arange(1, 16), size=n, replace=False)) if self.rng.random() < .5 else list(range(2, 16, 2))
        bar = [(0, 2, 0, 1)] + [(s, 1.6, a + (k % 2), int(self.rng.choice([1, 1, 2, 2, 3]))) for k, s in enumerate(on)]
        drop = int(self.rng.integers(1, len(bar)))
        return [(b * 16 + self.i.late(s), ln, self.i.note(d, o)) for b in range(bars) for k, (s, ln, d, o) in enumerate(bar) if not (b % 2 and k == drop)]

    # 808 lines: all follow the tune's rhythm, each says it differently
    def bass(self, bars, how="follow"):
        out = []
        for b in range(bars):
            low, limit = self.i.low(b), 11 if b % 8 in self.i.holes else 16
            if how == "held":
                out.append((b * 16, limit - 1, low, low - 12 if b % 4 == 3 and low - 12 >= 26 else None))
                continue
            if how == "sparse":
                hits = [0, 10] if b % 2 == 0 else [0]
            elif how == "pump":
                hits = [2, 6, 10, 14]
            else:
                hits = self.onsets(b)
            hits = [h for h in hits if h < limit]
            for k, s in enumerate(hits):
                end = min(hits[k + 1] if k + 1 < len(hits) else limit, s + 8)
                m, slide = low, None
                if how == "wild" and k % 2:
                    m = low + 12
                elif how in ("follow", "wild") and k == len(hits) - 1 and k and b % 2:
                    near = [d for t, _, d in self.i.hook if int(t) // 16 == b % 8 and int(t) % 16 == s]
                    from .melody import fold
                    slide = fold(self.i.note(near[0])) if near else low + 12
                if how == "wild" and b % 2 and k == len(hits) - 1 and end - s >= 3:
                    third = (end - s) / 3
                    out += [(b * 16 + s + third * j, third, m if j < 2 else low, None) for j in range(3)]
                else:
                    out.append((b * 16 + s, end - s, m, slide if slide != m else None))
        return out

    def trap(self, bars, bass, level=2):
        rng, out = self.rng, []
        out += [(s, "kick", 1.0 if s % 16 == 0 else .85) for s, _, _, _ in bass if float(s).is_integer()]
        for b in range(bars):
            o = b * 16
            out += [(o + 8, "clap", 1), (o + 8, "snare", .85)]
            if level >= 1:
                out += [(o + s, "hat", .85 if s % 4 == 0 else .55) for s in self.i.hats if not (b % 4 == 3 and s > 11)]
            if level >= 2:
                if b % 2 == 0:
                    out.append((o + int(rng.choice([2, 6, 10, 14])), "open", .7))
                if b % 4 == 1:
                    s = int(rng.choice([4, 12]))
                    out += [(o + s + k * .5, "hat", .35 + .06 * k) for k in range(int(rng.choice([4, 6, 8])))]
                if b % 4 == 3:
                    out += [(o + s, "snare", .35 + .1 * k) for k, s in enumerate(sorted(rng.choice(np.arange(10, 16), size=3, replace=False)))]
                    out += [(o + 13, "tom_l", .6), (o + 14, "tom_r", .6)]
                if b % 2:
                    out.append((o + int(rng.choice([3, 5, 11])), "perc", .5))
        return [(float(s), n, v) for s, n, v in out]


# ---- scenes ------------------------------------------------------------------

def scene(kind, w, bars, again):
    """`again` = second time this scene appears, so it has to come back changed."""
    i, rng = w.i, w.rng
    n, bass, drums, half = {}, [], [], bars // 2
    if kind == "alone":
        n["own"] = w.tune(bars, 0 if not again else 4, octave=2, long=1.3)
        n["own"] += [(b * 16, 14, m) for b in range(bars) for m in i.chord(b, 0, 3)] if not again else []
    elif kind == "swell":
        n = {"pad": w.pads(bars), "own": w.tune(bars, octave=1, stretch=2, long=1.0)}
        bass = w.bass(bars, "held") if again else []
    elif kind == "ghosts":
        n = {"chop": w.tune(bars, octave=1), "pad": w.pads(bars), "grit": [(0, bars * 16 - 2, i.note(0, 2))]}
        drums = [(b * 16 + 8, "clap", .6) for b in range(half, bars)]
    elif kind == "bare":
        bass = w.bass(bars, "wild" if again else "follow")
        drums = w.trap(bars, bass, 0 if not again else 1)
        n["grit"] = [(0, bars * 16 - 2, i.note(0, 2))]
        n["stabs"] = [(b * 16, 1.5, m) for b in range(0, bars, 2) for m in i.chord(b)]
    elif kind == "panned":
        t = w.tune(bars, octave=2)
        n = {"left": [x for x in t if int(x[0]) % 16 < 8], "right": [x for x in t if int(x[0]) % 16 >= 8]}
        n["pulse"] = [(s, 1.5, i.note(0)) for s in range(0, bars * 16, 4)]
        bass = w.bass(bars, "sparse")
        drums = w.trap(bars, bass, 1)
    elif kind == "rise":
        loop = max(4, bars * 4)
        n["own"], n["hook"], s = [], [], 0
        while s < bars * 16 - 2:                                   # the same fragment, cut shorter and shorter
            frag = [(s + x[0], min(x[1], 2), x[2]) for x in w.tune(1) if x[0] < loop]
            n["own" if s < bars * 8 else "hook"] += [x for x in frag if x[0] < bars * 16]
            s, loop = s + loop, max(2, loop // 2 if s >= bars * 4 else loop)
        n["pad"] = w.pads(bars)
        k = bars * 16
        drums = [(s, "snare", .15 + .7 * s / k) for s in list(range(0, k // 2, 4)) + list(range(k // 2, 3 * k // 4, 2)) + list(range(3 * k // 4, k - 2))]
    elif kind == "rage":
        n = {"pulse": [(s, 1.4, i.note(0)) for s in range(0, bars * 16, 2)], "riff": w.riff(bars)}
        n["stabs"] = [x for x in w.stabs(bars, thin=True) if again or x[0] >= half * 16]
        n["answer"] = [x for x in w.gaps(bars) if again]
        bass = w.bass(bars, "wild" if again else "follow")
        drums = w.trap(bars, bass)
    elif kind == "hook":
        n = {"hook": w.tune(bars), "stabs": w.stabs(bars), "answer": [x for x in w.gaps(bars) if again or x[0] >= half * 16]}
        n["wide"] = w.stabs(bars, octave=2, size=3) if again else []
        n["own"] = w.tune(bars, octave=1) if again else []
        bass = w.bass(bars, "wild" if again and rng.random() < .5 else "follow")
        drums = w.trap(bars, bass)
    elif kind == "stripped":
        n = {"own": w.tune(bars, octave=2), "answer": [x for x in w.gaps(bars) if x[0] >= half * 16]}
        bass = w.bass(bars, "follow")
        drums = w.trap(bars, bass)
    elif kind == "siren":
        n["siren"] = [(b * 16 + s, ln, i.note(i.chords[b % 8] + d, 3 if d < 3 else 2)) for b in range(bars) for s, ln, d in (((0, 10, 4), (10, 6, 2)) if b % 2 == 0 else ((0, 14, 0),))]
        n["riff" if again else "pulse"] = w.riff(bars) if again else [(s, 1.4, i.note(0)) for s in range(0, bars * 16, 2)]
        n["stabs"] = w.stabs(bars, thin=True)
        bass = w.bass(bars, "wild")
        drums = w.trap(bars, bass)
    elif kind == "chant":
        one = [(s, 1.5, i.note(d, 1)) for s, _, d in i.hook if s < 16][:4] or [(0, 2, i.note(0, 1))]
        n["chop"] = [(b * 16 + s, ln, m) for b in range(bars) for s, ln, m in one]
        n["stabs"] = [(b * 16 + s, 1, m) for b in range(bars) for s in (0, 12) for m in i.chord(b)]
        bass = w.bass(bars, "follow")
        drums = w.trap(bars, bass) + [(float(b * 16 + s), "tom_l" if s % 8 else "tom_r", .6) for b in range(half, bars) for s in (3, 6, 11)]
    elif kind in ("metal", "duel"):
        root = lambda b: i.low(b) + 12
        for b in range(bars):
            hits = w.onsets(b)
            fast = kind == "metal" and b % 2 == 1
            n.setdefault("chug", []).extend((b * 16 + s, 1, root(b)) for s in range(0, 16, 1 if fast else 2) if s not in hits)
            n["chug"] += [(b * 16 + s, 2.5, root(b) + (1 if s >= 12 and kind == "metal" else 0)) for s in hits]
            feet = range(16) if fast else hits
            drums += [(b * 16 + s, "rkick", .75 if fast else 1) for s in feet] + [(b * 16 + s, "rsnare", 1) for s in ((4, 12) if kind == "metal" else (8,))]
            drums += [(b * 16 + s, "ropen", .5) for s in range(0, 16, 4)] + ([(b * 16, "crash", .6)] if b % 2 == 0 else [])
            if b == bars - 1:
                drums += [(b * 16 + 8 + k, "rtom", .5 + .05 * k) for k in range(8)]
        if kind == "duel":
            n["solo1"], n["solo2"] = w.tune(bars, octave=1, long=1.2), w.tune(bars, octave=1, third=2, long=1.2)
        elif again or bars > 4:
            n["riff"] = [x for x in w.riff(bars) if x[0] >= half * 16]
        bass = w.bass(bars, "held")
    elif kind == "club":
        n["stabs"] = [(b * 16 + s, 1.6, m) for b in range(bars) for s in (2, 6, 10, 14) for m in i.chord(b)]
        n["hook"] = w.tune(bars, octave=2)
        n["wide"] = [(b * 16 + s, 1, i.chord(b, 2)[s % 3]) for b in range(half, bars) for s in range(16) if s % 4 != 3]
        bass = w.bass(bars, "pump")
        for b in range(bars):
            drums += [(b * 16 + s, "kick", 1) for s in (0, 4, 8, 12)] + [(b * 16 + s, "clap", .8) for s in (4, 12)]
            drums += [(b * 16 + s, "open", .8) for s in (2, 6, 10, 14)] + [(b * 16 + s, "hat", .5) for s in range(1, 16, 2)]
    elif kind == "wobble":
        n["growl"] = [(b * 16 + s, ln, i.low(b) + 12 + d) for b in range(bars) for s, ln, d in (((0, 6, 0), (6, 5, 0)) if b % 2 == 0 else ((0, 4, 0), (4, 3, 12), (8, 7, 1 if i.mode == "phrygian" else 3)))]
        n["hook"] = [x for x in w.tune(bars, octave=2) if int(x[0]) % 32 >= 24]
        bass = w.bass(bars, "sparse")
        for b in range(bars):
            drums += [(b * 16, "kick", 1), (b * 16 + 8, "rsnare", 1), (b * 16 + 8, "clap", 1)] + ([(b * 16 + 6, "kick", .8)] if b % 2 else [])
            drums += [(b * 16 + s, "hat", .5) for s in (4, 12, 14)]
    elif kind == "breaks":
        t = w.tune(bars, octave=2)
        n = {"own": t, "pad": w.pads(bars)}
        bass = w.bass(bars, "sparse")
        for b in range(bars):
            for s, k, v in ((0, "rkick", 1), (2, "rkick", .8), (4, "rsnare", 1), (7, "rsnare", .45), (9, "rsnare", .4), (10, "rkick", .95), (12, "rsnare", 1), (15, "rsnare", .5)):
                drums.append((b * 16 + (s if b % 4 != 3 or s < 8 else (s * 3) % 16), k, v))
            drums += [(b * 16 + s, "hat", .5) for s in range(0, 16, 2)]
    elif kind == "bounce":
        n = {"left": w.stabs(bars, octave=1, size=3), "own": w.tune(bars, octave=2)}
        bass = w.bass(bars, "follow")
        for b in range(bars):
            drums += [(b * 16 + s, "kick", 1) for s in (0, 3, 6, 10)] + [(b * 16 + s, "clap", .9) for s in (4, 7, 12, 14 if b % 2 else 12)]
            drums += [(b * 16 + s, "perc", .5) for s in (2, 5, 8, 11, 13)] + [(b * 16 + s, "hat", .5) for s in range(0, 16, 2)]
    if again:                                                       # coming back means coming back bigger, or at least different
        extra = {"answer": lambda: w.gaps(bars), "pad": lambda: w.pads(bars), "wide": lambda: w.stabs(bars, octave=2, size=3, thin=True),
                 "siren": lambda: [(b * 16, 14, i.note(i.chords[b % 8] + 4, 2)) for b in range(0, bars, 2)],
                 "own": lambda: w.tune(bars, octave=1, third=2)}
        new = [k for k in extra if k not in n]
        for k in rng.choice(new, size=min(2 if SCENES[kind][0] >= 2 else 1, len(new)), replace=False):
            n[str(k)] = extra[str(k)]()
        if bass and kind in ("panned", "wobble", "breaks", "bounce", "duel"):
            bass = w.bass(bars, "wild")
    # nothing sits still: halfway through a loud 8-bar scene the lights go out for a moment
    if bars == 8 and drums and kind not in ("rise", "ghosts") and rng.random() < .6:
        cut = 60
        drums = [d for d in drums if not cut <= d[0] < 64]
        bass = [x for x in bass if not cut <= x[0] < 64]
    n = {k: v for k, v in n.items() if v}
    return dict(kind=kind, bars=bars, notes=n, bass=bass, drums=[(float(s), k, v) for s, k, v in drums])


def compose(p, seed):
    rng = np.random.default_rng(seed)
    idea = new_idea(p, rng)
    beat = Beat(p["bpm"], p["tune"], idea, make_parts(p, rng))
    w, start, seen = Writer(idea, rng), 0, set()
    plan = p["plan"]
    total = sum(b for _, b in plan)
    lift, last = False, None
    for k, (kind, bars) in enumerate(plan):
        s = scene(kind, w, bars, kind in seen)
        seen.add(kind)
        energy = SCENES[kind][0]
        after = SCENES[plan[k + 1][0]][0] if k + 1 < len(plan) else -1
        lift = lift or (p["key_jump"] and start >= total * .6 and energy >= 2)      # at most one key change, and only late
        choices = {True: ("hush", "scream", "tape", "hush"), False: ("cut", "stutter", "fill", "tape", "cut")}[after > energy]
        choices = [c for c in choices if c != last]
        leave = str(rng.choice(choices)) if after >= 0 else str(rng.choice(["ring", "tape", "cut"]))
        s.update(start=start, key=p["key_jump"] if lift else 0, enter=energy >= 2 and (k == 0 or SCENES[plan[k - 1][0]][0] < 2), exit=leave)
        if leave == "fill":
            e = bars * 16
            s["drums"] = [d for d in s["drums"] if d[0] < e - 6] + [(e - 6 + j * .5, "snare", .35 + .05 * j) for j in range(12)]
        last = leave
        start += bars
        beat.scenes.append(s)
    used = {x for s in beat.scenes for x in s["notes"]}
    beat.parts = {k: v for k, v in beat.parts.items() if k in used}
    return beat
