"""Writes beats the way they get made in a DAW: short 4-bar patterns, then a playlist of
which pattern plays when. Steps are 16th notes. Notes are (step, length, midi).

Three lanes, each from producers breaking down that side of Slayr's catalogue:
  rage      F#/D#/A# minor, a pulsing root, neighbouring notes thrown across octaves, half-step
            guitar with live drums, a second 808 pattern as the switch-up
  melodic   bouncy saw chords with gaps, a lead simple enough to hum, plucks up high
  abstract  squelchy resonant textures, an out-of-scale note, 3-over-4 rhythm shifts
Shared rules: one tempo, at most one key change, silence at the end of every other bar.
"""
from dataclasses import dataclass, field
import numpy as np

MINOR = (0, 2, 3, 5, 7, 8, 10)
BLOCK = 64                                              # 4 bars


@dataclass
class Beat:
    lane: str
    bpm: int
    tune: float                                         # cents the whole beat is detuned
    parts: dict = field(default_factory=dict)           # name -> dict(role, clips={variant: notes}, fx, level, pan, cut)
    bass: dict = field(default_factory=dict)            # variant -> [(step, len, midi, slide)]
    drums: dict = field(default_factory=dict)           # variant -> [(step, name, velocity)]
    playlist: list = field(default_factory=list)        # one dict per 4-bar block
    root: int = 42


def deg(root, d):
    return root + MINOR[d % 7] + 12 * (d // 7)


def loop(bar_notes, bars=4, change=None):
    """Repeat one bar across the pattern. change(bar, note) can edit or drop (None) a note."""
    out = []
    for b in range(bars):
        for s, ln, m in bar_notes:
            n = (s, ln, m)
            if change:
                n = change(b, n)
            if n:
                out.append((n[0] + b * 16, n[1], n[2]))
    return out


def thin(notes, rng, gaps=1):
    """Take a note or two out of every bar. The hole is what makes it bounce."""
    out = []
    drop = {int(x) for x in rng.choice([4, 6, 8, 10, 12, 14], size=gaps, replace=False)}
    for n in notes:
        if n[0] % 16 not in drop:
            out.append(n)
    return out


def octave_scatter(rng, pair, root_note, hits):
    """Two neighbouring notes against the root, thrown up and down octaves in a fixed, repeatable way."""
    bar = []
    for i, s in enumerate(hits):
        m = root_note if s % 16 == 0 else pair[i % 2]
        bar.append((s, 2, m + 12 * int(rng.choice([0, 0, 1, 1, 2], p=[.25, .15, .3, .15, .15]))))
    return bar


# ---- 808s and drums -------------------------------------------------------

def write_808(rng, line, root):
    """`line` is the bass note for each bar. Every other bar ends in silence."""
    shapes = [[0, 6, 10], [0, 3, 8], [0, 7, 10], [0, 3, 6, 11], [0, 6, 8]]
    a, b = shapes[int(rng.integers(5))], shapes[int(rng.integers(5))]
    main, switch = [], []
    for k, note in enumerate(line):
        hits = a if k % 2 == 0 else b
        limit = 16 if k % 2 == 0 else 12                 # the pause
        hits = [h for h in hits if h < limit - 1]
        for i, s in enumerate(hits):
            end = min(hits[i + 1] if i + 1 < len(hits) else limit, s + 6)
            slide = note + 12 if (k == 3 and i == len(hits) - 1) or rng.random() < 0.1 else None
            main.append((s + 16 * k, end - s, note, slide))
        # switch-up: rapid doubles, jumps up an octave, longer hole
        quick = [(0, 2, 0), (3, 1, 0), (4, 2, 12), (8, 2, 0), (10, 1, 12), (11, 2, 0)] if k % 2 == 0 else \
                [(0, 5, 0), (6, 4 / 3, 0), (6 + 4 / 3, 4 / 3, 12), (6 + 8 / 3, 4 / 3, 0)]
        switch += [(s + 16 * k, ln, note + up, None) for s, ln, up in quick]
    held = [(16 * k, 14, n, n - 12 if k == 3 and n - 12 >= 24 else None) for k, n in enumerate(line)]
    return {"main": main, "switch": switch, "held": held}


def write_drums(rng, bass, feel):
    def kicks(line):
        return [(s, "kick", 1.0 if s % 16 == 0 else .85) for s, _, _, _ in line if s == int(s)]

    def back(clap=1.0):
        out = []
        for b in range(4):
            out += [(b * 16 + 8, "clap", clap), (b * 16 + 8, "snare", .9)]
        return out

    accents = [(13, .45), (29, .35), (30, .5), (61, .4), (62, .55), (63, .65)] if feel != "abstract" else [(27, .5), (45, .4), (62, .6)]
    pat = {"rage": (0, 2, 4, 6, 8, 10, 12, 14), "melodic": (0, 2, 3, 4, 6, 8, 10, 11, 12, 14), "abstract": (0, 3, 6, 8, 11, 14)}[feel]
    hats = [(b * 16 + s, "hat", .9 if s % 4 == 0 else .55) for b in range(4) for s in pat if not (b % 2 and s > 12)]
    rolls = [(32 + 12 + k * .5, "hat", .35 + .06 * k) for k in range(8)] + [(16 + 4 + k * 2 / 3, "hat", .5) for k in range(3)]
    opens = [(b * 16 + s, "open", .7) for b in range(4) for s in ((10,) if b % 2 == 0 else (2,))]
    toms = [(54, "tom_l", .7), (57, "tom_r", .7), (60, "tom_l", .6)]
    fill = [(56 + k * .5, "snare", .3 + .045 * k) for k in range(16)]
    main = kicks(bass["main"]) + back() + [(s, "snare", v) for s, v in accents] + hats + rolls + opens
    rock = []
    for b in range(4):
        rock += [(b * 16 + s, "rkick", 1) for s in (0, 3, 6, 10)] + [(b * 16 + s, "rsnare", 1) for s in (4, 12)]
        rock += [(b * 16 + s, "crash", .55) for s in (0, 8)] + [(b * 16 + s, "ropen", .5) for s in (0, 4, 8, 12)]
    run = [(48 + k, "rsnare", .35 + .04 * k) for k in range(16)] + [(56 + k * .5, "rtom", .5) for k in range(0, 16, 2)]
    return {
        "main": main,
        "full": main + toms + [(b * 16 + s, "perc", .5) for b in range(4) for s in (3, 11)],
        "switch": kicks(bass["switch"]) + back() + hats + [(b * 16 + 14, "open", .7) for b in range(4)] + rolls,
        "bare": kicks(bass["main"]) + back(.8),
        "turn": [h for h in main if h[0] < 56] + fill,
        "rock": rock,
        "rock_run": [h for h in rock if h[0] < 48] + run,
        "riser": [(s, "snare", .15 + .7 * s / 64) for s in list(range(0, 32, 4)) + list(range(32, 48, 2)) + list(range(48, 60))],
    }


def part(role, level, clips, fx=(), pan=0.0, cut=200, drive=4):
    return dict(role=role, level=level, clips=clips, fx=tuple(fx), pan=pan, cut=cut, drive=drive)


# ---- lanes ----------------------------------------------------------------

def rage(p, rng):
    """After the 'Turn It Up' and 'Wipe Yo Nose' breakdowns."""
    r = 42 + p["root"]                                   # around F#
    b = Beat("rage", p["bpm"], p["tune"], root=r)
    low = r - 12 if r - 12 >= 28 else r
    line = [[0, 0, 0, 1], [0, 0, 8, 7], [0, 0, 0, -2], [0, 1, 0, 1]][p["line"]]
    b.bass = write_808(rng, [low + x - (12 if low + x > 41 else 0) for x in line], r)
    b.drums = write_drums(rng, b.bass, "rage")
    pair = [(r + 3, r + 2), (r + 1, r + 12), (r + 8, r + 7)][p["pair"]]      # neighbours: b3/2, b2/root, b6/5
    hits = [[0, 2, 4, 6, 8, 10, 12, 14], [0, 3, 4, 6, 8, 11, 12, 14], [0, 2, 3, 6, 8, 10, 11, 14]][p["grid"]]
    bar = octave_scatter(rng, (pair[0] + 12, pair[1] + 12), r + 12, hits)
    wrong = lambda k, n: (n[0], n[1], r + 25) if k == 3 and n[0] == 8 else n    # flat second, out of the minor scale
    lead = loop(bar, change=wrong)
    motif = [(0, 2, r + 12), (3, 2, r + 15), (6, 2, r + 14), (10, 2, r + 12), (12, 3, r + 13 if p["pair"] == 1 else r + 11 + 8)]
    b.parts = {
        "pulse": part("pulse", .55, {"a": [(s, 1.4, r) for s in range(0, 64, 2)], "b": [(s, 1.4, r + (12 if s % 8 == 6 else 0)) for s in range(0, 64, 2)]}, ["gate"], cut=110, drive=9),
        "lead": part("lead", 1.0, {"a": lead, "thin": thin(lead, rng), "half": [n for n in lead if n[0] % 32 < 16]}, ["squash", "delay"], drive=8),
        "pluck": part("pluck", .55, {"a": loop(motif), "up": [(s, ln, m + 12) for s, ln, m in loop(motif)]}, ["gate2", "delay"], pan=.45, cut=350, drive=7),
        "wall": part("saw", .6, {"a": [(k * 16, 15, r + x + o) for k, x in enumerate(line) for o in (0, 7, 12)] + [(k * 16 + s, 2, r + 24 + t) for k in range(4) for s, t in ((4, 3), (7, 2), (12, 0))]}, ["squash"], cut=160, drive=12),
        "texture": part("texture", .4, {"a": [(0, 30, r + 12), (32, 30, r + 13)]}, ["squelch"], pan=-.4, cut=400),
        "noise": part("noise", .22, {"a": [(0, 60, r + 12)]}, ["gate2"], pan=.3, cut=700),
        "guitar": part("GUITAR", .9, {"a": loop([(0, 1, r), (1, 1, r), (3, 1, r), (4, 2, r + 1), (6, 1, r), (8, 1, r), (10, 1, r), (11, 1, r), (12, 4, r + (3 if p["pair"] == 0 else 1))],
                                                change=lambda k, n: (n[0], n[1], n[2] + (0 if k < 3 or n[0] < 8 else 7))),
                                      "accent": [(k * 16, 6, r + line[k]) for k in range(4)]}, cut=80, drive=0),
        "squeal": part("GUITAR_LEAD", .45, {"a": [(12, 4, r + 25), (28, 4, r + 24), (44, 4, r + 25), (56, 8, r + 31)]}, ["delay"], pan=-.5, cut=400),
    }
    G = dict(guitar="a", drums="rock", squeal="a", bass="held")
    up = p["key_jump"]
    b.playlist = [
        dict(texture="a", noise="a", pulse="a", open_up=True, scream=True),
        dict(G, drums="rock_run", texture="a", hush=4),
        dict(pulse="a", lead="a", bass="main", drums="main", hit=True),
        dict(pulse="a", lead="a", pluck="a", bass="main", drums="turn", stutter=True),
        dict(pulse="a", lead="thin", pluck="a", wall="a", bass="main", drums="full"),
        dict(pulse="b", wall="a", pluck="up", texture="a", bass="switch", drums="switch", tape=True),
        dict(pulse="a", bass="main", drums="bare", texture="a", hit=True),
        dict(pulse="a", lead="half", bass="main", drums="turn", pluck="a"),
        dict(G, lead="half", hit=True),
        dict(G, drums="rock_run", pulse="a", hush=6, scream=True),
        dict(pulse="a", lead="a", wall="a", bass="main", drums="full", hit=True, key=up),
        dict(pulse="b", lead="thin", pluck="up", wall="a", bass="main", drums="turn", stutter=True, key=up),
        dict(pulse="a", lead="a", pluck="a", wall="a", guitar="accent", texture="a", bass="switch", drums="switch", key=up),
        dict(pulse="b", lead="a", pluck="up", wall="a", guitar="accent", bass="main", drums="full", tape=True, key=up),
        dict(texture="a", noise="a", pulse="a", close=True, key=up),
    ]
    return b


def melodic(p, rng):
    """After the Half Blood step-by-step and the 'Eyesight' remake: saws with bounce, simple lead, space."""
    r = 45 + p["root"]
    b = Beat("melodic", p["bpm"], p["tune"], root=r)
    prog = [(5, 6, 0, 4), (5, 2, 6, 0), (0, 5, 3, 6), (3, 4, 0, 0)][p["line"]]       # leans on VI and i, not the bright I
    roots = [deg(r, d) for d in prog]
    fold = lambda m: m - 12 * max(0, int(np.ceil((m - 40) / 12)))
    b.bass = write_808(rng, [fold(m) for m in roots], r)
    b.drums = write_drums(rng, b.bass, "melodic")
    groove = [[(0, 1), (1, 2), (6, 2), (10, 3)], [(0, 1), (2, 1), (5, 2), (8, 1), (11, 3)], [(0, 2), (3, 2), (8, 1), (9, 2), (14, 1)]][p["grid"]]

    def chord(d, wide):
        notes = [deg(r + 12, d + k) for k in (0, 2, 4, 6)]
        notes = [n - 12 if n > r + 26 else n for n in notes]
        return notes + ([notes[0] + 12, notes[2] + 12] if wide else [])

    stabs = [(k * 16 + s, ln, m) for k, d in enumerate(prog) for s, ln in groove for m in chord(d, False)]
    big = [(k * 16 + s, ln, m) for k, d in enumerate(prog) for s, ln in groove[:2] for m in chord(d, True)]
    # the lead: a falling phrase answered by a rising one, mostly rests
    top = [int(x) for x in ((4, 2, 1, 0), (6, 4, 3, 4), (7, 6, 4, 2))[p["pair"]]]
    down = [(0, 3, top[0]), (4, 3, top[1]), (8, 6, top[2])]
    rise = [(0, 3, top[3]), (4, 3, top[2]), (8, 4, top[1]), (12, 4, top[0] + 1)]
    lead = [(k * 16 + s, ln, deg(r + 24, d)) for k, ph in enumerate((down, rise, down, [(0, 3, top[3]), (4, 8, top[2])])) for s, ln, d in ph]
    high = [(k * 16 + s, 1, deg(r + 24, prog[k] + t)) for k in range(4) for s, t in ((2, 0), (5, 4), (7, 2), (10, 7), (13, 4))]
    arp = [(s, 1, chord(prog[s // 16], False)[(s * 3) % 4] + 12) for s in range(64) if s % 16 not in (7, 15)]
    b.parts = {
        "saws": part("saw", .72, {"a": stabs, "thin": thin(stabs, rng)}, ["squash"], cut=170, drive=9),
        "saws2": part("saw", .42, {"a": big}, ["squash"], pan=.25, cut=300, drive=10),
        "lead": part("lead", .95, {"a": lead, "answer": [n for n in lead if (n[0] // 16) % 2]}, ["delay"], cut=300, drive=6),
        "high": part("pluck", .42, {"a": high}, ["delay"], pan=-.6, cut=600, drive=5),
        "arp": part("pluck", .3, {"a": arp}, ["gate2"], pan=.65, cut=600, drive=6),
        "pad": part("pad", .4, {"a": [(k * 16, 16, m) for k, d in enumerate(prog) for m in chord(d, False)]}, ["phaser"], cut=250, drive=3),
        "fx": part("noise", .2, {"a": [(0, 28, r + 24), (32, 28, r + 19)]}, ["squelch"], pan=-.3, cut=700),
    }
    up = p["key_jump"]
    b.playlist = [
        dict(pad="a", lead="a", open_up=True),
        dict(pad="a", arp="a", saws="thin", fx="a", drums="riser", hush=4),
        dict(saws="a", lead="a", bass="main", drums="main", hit=True),
        dict(saws="a", saws2="a", lead="a", high="a", bass="main", drums="turn", stutter=True),
        dict(saws="thin", arp="a", bass="main", drums="main", fx="a"),
        dict(saws="a", arp="a", lead="answer", bass="main", drums="turn", tape=True),
        dict(pad="a", high="a", bass="held", hit=True),
        dict(pad="a", high="a", lead="a", fx="a", drums="riser", hush=6),
        dict(saws="a", saws2="a", lead="a", arp="a", bass="main", drums="full", hit=True),
        dict(saws="thin", saws2="a", high="a", arp="a", bass="switch", drums="switch", stutter=True),
        dict(lead="a", bass="main", drums="bare", fx="a", hush=4),
        dict(saws="a", saws2="a", lead="a", high="a", arp="a", bass="main", drums="full", hit=True, key=up),
        dict(saws="a", saws2="a", lead="a", high="a", arp="a", pad="a", bass="switch", drums="turn", key=up, tape=True),
        dict(pad="a", lead="a", close=True, key=up),
    ]
    return b


def abstract(p, rng):
    """After the 'Never Go Down' sound design breakdown: texture first, notes second."""
    r = 39 + p["root"]
    b = Beat("abstract", p["bpm"], p["tune"], root=r)
    low = r - 12 if r - 12 >= 27 else r
    b.bass = write_808(rng, [low, low, low + 1, low], r)
    b.drums = write_drums(rng, b.bass, "abstract")
    cell = [[(0, 3, 0), (4, 2, 1), (8, 3, 0), (13, 2, 7)], [(0, 2, 0), (3, 2, 6), (6, 5, 1), (12, 2, 0)], [(2, 2, 3), (5, 2, 1), (8, 5, 0), (14, 1, 12)]][p["grid"]]
    riff = loop([(s, ln, r + 12 + m) for s, ln, m in cell], change=lambda k, n: None if k == 1 and n[0] >= 8 else ((n[0], n[1], n[2] + 12) if k == 3 and n[0] < 4 else n))
    ghost = [(k * 16 + s, 1, r + 24 + m) for k in range(4) for s, m in ((1, 0), (6, 1), (11, 6))]
    b.parts = {
        "squelch": part("lead", .95, {"a": riff, "thin": thin(riff, rng)}, ["squelch"], cut=180, drive=5),
        "body": part("pulse", .5, {"a": riff}, ["squash"], cut=120, drive=14),
        "drone": part("texture", .42, {"a": [(0, 62, r + 12), (0, 62, r + 18)]}, ["phaser", "gate2"], pan=-.35, cut=350, drive=8),
        "ghost": part("pluck", .4, {"a": ghost}, ["squelch", "delay"], pan=.6, cut=700, drive=5),
        "grit": part("noise", .26, {"a": [(0, 14, r + 12), (32, 14, r + 13)]}, ["squelch"], pan=.4, cut=800),
        "wall": part("saw", .55, {"a": [(k * 16, ln, r + x + o) for k, x in enumerate((0, 0, 1, 0)) for ln in (10,) for o in (0, 6, 12)]}, ["squash"], cut=170, drive=16),
        "guitar": part("GUITAR", .7, {"a": loop([(0, 3, r), (6, 2, r + 1), (10, 1, r), (11, 1, r)])}, ["gate2"], cut=80, drive=0),
    }
    up = p["key_jump"]
    b.playlist = [
        dict(drone="a", grit="a", open_up=True),
        dict(drone="a", squelch="thin", ghost="a", scream=True, hush=6),
        dict(squelch="a", body="a", bass="main", drums="main", hit=True),
        dict(squelch="a", body="a", ghost="a", bass="main", drums="turn"),
        dict(squelch="a", body="a", ghost="a", bass="main", drums="full", triplet=True),
        dict(squelch="thin", wall="a", grit="a", bass="switch", drums="switch", tape=True),
        dict(drone="a", ghost="a", bass="held", hit=True),
        dict(drone="a", squelch="a", drums="bare", bass="main", hush=4),
        dict(wall="a", guitar="a", squelch="a", bass="main", drums="full", hit=True),
        dict(wall="a", guitar="a", squelch="a", ghost="a", bass="switch", drums="switch", stutter=True),
        dict(body="a", grit="a", bass="main", drums="bare", triplet=True, hush=4),
        dict(squelch="a", body="a", wall="a", ghost="a", bass="main", drums="full", hit=True, key=up),
        dict(squelch="a", body="a", wall="a", guitar="a", grit="a", bass="switch", drums="turn", triplet=True, tape=True, key=up),
        dict(drone="a", grit="a", close=True, key=up),
    ]
    return b


LANES = {"rage": rage, "melodic": melodic, "abstract": abstract}
