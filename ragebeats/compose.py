"""Writes the notes and the song structure. Times are in 16th steps.

A beat has three "worlds". A is the main idea. B is a different key, chords,
melody, groove and sounds. C brings A's melody back in a higher key. A form lists
which world plays in which kind of section, and layers join every two bars."""
from dataclasses import dataclass, field
from .melody import dance, write_808_story, write_hook, write_reply

STABS = [
    [(0, 3), (3, 3), (6, 4), (10, 2), (12, 4)],
    [(0, 5), (6, 2), (8, 3), (11, 5)],
    [(0, 2), (3, 2), (6, 2), (8, 2), (11, 2), (14, 2)],
    [(0, 6), (6, 6), (12, 4)],
    [(0, 3), (4, 2), (7, 3), (10, 3), (14, 2)],
]

FORMS = {   # (kind of section, world, bars)
    "climb": [("intro", "A", 4), ("build", "A", 8), ("drop", "A", 8), ("strip", "A", 4), ("verse", "A", 8),
              ("breakdown", "B", 4), ("build", "B", 8), ("edm", "B", 8), ("build", "C", 4), ("drop", "C", 12),
              ("outro", "C", 4)],
    "flip": [("intro", "A", 4), ("build", "A", 8), ("drop", "A", 8), ("dnb", "A", 8), ("breakdown", "B", 4),
             ("build", "B", 8), ("dubstep", "B", 8), ("drop", "B", 8), ("strip", "C", 4), ("drop", "C", 8),
             ("outro", "C", 4)],
    "fakeout": [("intro", "A", 4), ("build", "A", 8), ("fake", "A", 2), ("drop", "A", 8), ("verse", "B", 8),
                ("build", "B", 8), ("metal", "B", 8), ("breakdown", "C", 4), ("build", "C", 4), ("drop", "C", 8),
                ("edm", "C", 8), ("outro", "C", 4)],
    "twoface": [("intro", "A", 4), ("build", "A", 8), ("drop", "A", 8), ("strip", "A", 4), ("build", "B", 8),
                ("drop", "B", 8), ("dnb", "B", 8), ("breakdown", "C", 4), ("build", "C", 4), ("metal", "C", 4),
                ("drop", "C", 8), ("outro", "C", 4)],
}
LOUD = {"drop", "strip", "verse", "edm", "dubstep", "metal", "dnb"}

# layers in the order they join during a drop, two bars at a time
STAGES = [
    {"chords", "chords2", "pad", "lead", "sample"},
    {"arp_l", "sub_chords", "hats2"},
    {"counter", "arp_r", "vox", "perc"},
    {"harmony", "octave", "runs", "swell"},
]


@dataclass
class Song:
    bars: int
    notes: list = field(default_factory=list)     # (bus, voice, step, len, [midi])
    glide: list = field(default_factory=list)     # (step, len, midi) for the sliding lead
    sample: list = field(default_factory=list)    # (world, bar, bar inside the loop, chopped?)
    bass: list = field(default_factory=list)      # (step, len, midi, slide)
    hits: list = field(default_factory=list)      # (step, name, velocity)
    stutters: list = field(default_factory=list)  # (step, len, slice)
    drops: list = field(default_factory=list)     # (step, len) of silence before a drop
    holes: list = field(default_factory=list)     # (step, len): only the 808 and voices play
    tape: list = field(default_factory=list)      # (step, len): the whole beat slows to a stop
    builds: list = field(default_factory=list)    # (first bar, bars)
    edm: list = field(default_factory=list)       # (first bar, bars)
    sections: list = field(default_factory=list)  # (kind, world, first bar, bars)
    worlds: dict = field(default_factory=dict)


@dataclass
class World:
    scale: tuple
    root: int
    prog: tuple
    leads: list       # per bar: [(step, len, scale degree)]
    dances: list      # four versions of the hook, plain to dressed up
    counter: list
    stab: list
    chords: list      # per bar: [midi]
    kicks: list
    low: list         # per bar: 808 root
    story: list       # four 808 lines, plain to wild
    voices: dict

    def note(self, d):
        return degree(self.scale, self.root, d)


def degree(scale, root, d):
    return root + scale[d % 7] + 12 * (d // 7)


def voicing(scale, root, d, spread):
    """7th chord, dropped near middle C, one note raised an octave for an open sound."""
    notes = [degree(scale, root, d + k) for k in (0, 2, 4, 6)]
    while notes[0] > 62:
        notes = [n - 12 for n in notes]
    if spread:
        notes[1] += 12
    return sorted(notes)


def write_groove(rng, scale, root, prog, busy):
    """A 4-bar kick idea, and an 808 line that grows out of it in four stages."""
    kicks, low, fifths = [], [], []
    options = [3, 6, 7, 10, 11, 13, 14]
    pattern = sorted(int(x) for x in rng.choice(options, size=2 + int(busy * 2.5), replace=False))
    for b in range(4):
        steps = [0] + pattern
        if b % 2:
            steps = steps[:-1] + [15 if rng.random() < .5 else steps[-1]]
        kicks.append(sorted(set(steps)))
        n = degree(scale, root, prog[b])
        while n > 38:
            n -= 12
        while n < 27:
            n += 12
        low.append(n)
        fifths.append((degree(scale, root, prog[b] + 4) - n) % 12)      # stays in key on every chord
    return kicks, low, write_808_story(rng, low, fifths, kicks)


def centre(root):
    root = 60 + root % 12
    return root - 12 if root > 66 else root


def make_worlds(p, recipe, rng):
    scale = recipe["scale"]
    options = recipe["choices"]

    def world(root, prog, leads, stab, voices):
        chords = [voicing(scale, root, d, bool(rng.random() < 0.6)) for d in prog]
        kicks, low, story = write_groove(rng, scale, root, prog, p["busy"])
        return World(scale, root, prog, leads, [dance(leads, prog, k, rng) for k in range(4)],
                     write_reply(rng, prog, leads), STABS[stab], chords, kicks, low, story, voices)

    names = ("chord_voice", "chord_voice2", "pad_voice", "lead_voice", "arp_voice", "arp_voice2", "counter_voice", "ensemble")
    va = {k: p[k] for k in names}
    vb = {}
    for k in names:                                  # B never reuses A's sound for the same job
        others = [v for v in options[k] if v != va[k]]
        vb[k] = others[int(rng.integers(len(others)))]
    vc = dict(va, chord_voice2=vb["chord_voice2"], arp_voice2=vb["arp_voice2"], counter_voice=vb["lead_voice"]
              if vb["lead_voice"] != "glide" else vb["counter_voice"])

    leads_a = write_hook(rng, p["progression"], p["lead_shape"])
    progs = [q for q in options["progression"] if q[0] != p["progression"][0]] or options["progression"]
    prog_b = tuple(progs[int(rng.integers(len(progs)))])
    leads_b = write_hook(rng, prog_b, p["lead_shape"] + 2)
    a = world(centre(p["root"]), p["progression"], leads_a, p["stab"], va)
    b = world(centre(p["root"] + p["shift"]), prog_b, leads_b, (p["stab"] + 2) % 5, vb)
    c = world(centre(p["root"] + p["lift"]), p["progression"], leads_a, (p["stab"] + 1) % 5, vc)
    return {"A": a, "B": b, "C": c}


def compose(p, recipe, rng):
    form = FORMS[p["form"]]
    song = Song(sum(n for _, _, n in form))
    song.worlds = make_worlds(p, recipe, rng)
    first = 0
    seen = {}
    for i, (kind, w, bars) in enumerate(form):
        song.sections.append((kind, w, first, bars))
        seen[kind] = seen.get(kind, 0) + 1
        following = form[i + 1][0] if i + 1 < len(form) else None
        SECTIONS[kind](song, song.worlds[w], w, first, bars, p, rng, seen[kind])
        end = (first + bars) * 16
        if kind == "build":
            finish_build(song, first, bars, p["silence"])
        elif following in ("breakdown", "build", "outro"):
            song.tape.append((end - 4, 4))           # power-down out of the loud part
        elif following:
            song.hits += [(end, "crash", .8), (end, "impact" if kind == "breakdown" else "glass", .6)]
        if following and kind != "build":
            song.hits.append((end - 8, "reverse", .7))
        first += bars
    song.hits.append((0, "glass", 0.7))
    return song


# ---- layers -------------------------------------------------------------

def lay(song, w, name, on, bar, i, rng, p, stage=0):
    """Write one bar of every layer in `on`. `i` counts bars since the section began,
    `stage` (0-3) is how far the hook and the 808 have developed."""
    b, at = i % 4, bar * 16
    chord, v, loop = w.chords[b], w.voices, w.dances[stage][b]

    def play(bus, voice, s, ln, notes):
        song.notes.append((bus, voice, at + s, ln, list(notes)))

    second_half = i % 8 >= 4
    shape = chord if not second_half else sorted(chord[1:] + [chord[0] + 12])    # inversion for bars 5-8
    if "chords" in on:
        for s, ln in w.stab:
            top = [shape[-1] + 12] if b == 3 and s >= 8 else []
            play("chords", v["chord_voice"], s, ln, shape + top)
    if "chords2" in on:
        for s, ln in w.stab:
            play("chords2", v["chord_voice2"], s, ln, chord)
    if "sub_chords" in on:
        play("sub_chords", "hoover", 0, 15, [chord[0] - 12, chord[0]])
    if "pad" in on:
        play("pad", v["pad_voice"], 0, 16, chord)
    if "swell" in on:                                # strings climbing the scale through the bar
        for k in range(4):
            play("swell", "tremolo", k * 4, 4, [w.note(w.prog[b] + 7 + k)])
    if "lead" in on:
        for s, ln, d in loop:
            if v["lead_voice"] == "glide":
                song.glide.append((at + s, ln, w.note(d)))
            else:
                play("lead", v["lead_voice"], s, ln, [w.note(d)])
    if "solo_hook" in on:                            # the hook, bare, on a real instrument
        for s, ln, d in w.leads[b]:
            play("solo2", v["counter_voice"], s, ln, [w.note(d)])
    if "octave" in on:
        for s, ln, d in loop:
            play("octave", "zap_pluck", s, ln, [w.note(d + 7)])
    if "harmony" in on:                              # a third above, like twin guitars
        for s, ln, d in loop:
            play("harmony", "guitar_lead", s, ln, [w.note(d + 2)])
    if "counter" in on:
        for s, ln, d in w.counter[b]:
            play("counter", v["counter_voice"], s, ln, [w.note(d)])
    if "arp_l" in on:
        order = [0, 2, 1, 3, 2, 0, 3, 1]
        for k in range(16):
            play("arp_l", v["arp_voice"], k, 1, [chord[order[k % 8]] + 12])
    if "arp_r" in on:
        for k in range(8):
            play("arp_r", v["arp_voice2"], k * 2 + 1, 1, [chord[(3 - k) % 4] + (24 if k % 3 == 0 else 12)])
    if "runs" in on and b in (1, 3):                 # slot-machine run up the scale
        for k in range(16):
            play("runs", "music_box" if b == 1 else "zap_pluck", 8 + k * 0.5, 0.5, [w.note(w.prog[b] + 7 + k % 8)])
    if "vox" in on:
        rhythm = (0, 3, 6, 8, 11, 14) if b % 2 else (2, 5, 10, 12)
        for k, s in enumerate(rhythm):
            play("vox", "vocal_chop", s, 2, [chord[(k * 2 + b) % 4] + 12])
    if "perc" in on:
        for s in (3, 6, 11, 14):
            play("perc", "taiko", s, 2, [48 + (s % 3) * 5])
    if "sample" in on or "loop" in on:
        song.sample.append((name, bar, b, "sample" in on))
    if "bass" in on:
        song.bass += [(at + s, ln, m, sl) for s, ln, m, sl in w.story[stage][b]]


def intro(song, w, name, first, bars, p, rng, nth):
    for i in range(bars):
        lay(song, w, name, {"loop"} | ({"swell"} if i >= 2 else set()), first + i, i, rng, p)


def outro(song, w, name, first, bars, p, rng, nth):
    for i in range(bars):
        lay(song, w, name, {"loop", "pad"} | ({"lead"} if i < 2 else set()), first + i, i, rng, p)


def build(song, w, name, first, bars, p, rng, nth):
    """Something joins every bar or two, then rolls speed up until the cut."""
    entry = [("loop", 0), ("pad", 0), ("arp_l", .12), ("counter", .25), ("arp_r", .37), ("lead", .5),
             ("vox", .5), ("swell", .62), ("chords2", .75), ("runs", .75)]
    if nth > 1:                                      # later builds open differently
        entry = [("pad", 0), ("vox", 0), ("arp_r", .12), ("loop", 0), ("lead", .25), ("perc", .37),
                 ("arp_l", .5), ("counter", .62), ("octave", .75), ("swell", .75)]
    song.builds.append((first, bars))
    for i in range(bars):
        part = i / bars
        lay(song, w, name, {x for x, t in entry if part >= t}, first + i, i, rng, p)
        at = (first + i) * 16
        if part >= 0.25:                             # heartbeat kick before the roll
            song.hits += [(at + s, "kick", .35 + .4 * part) for s in ((0, 8) if part < .5 else (0, 4, 8, 12))]
        if part >= 0.5:
            song.hits += [(at + s, "hat", .3 + .4 * part) for s in range(0, 16, 2)]


def finish_build(song, first, bars, silence):
    start, end = first * 16, (first + bars) * 16
    s = float(start + bars * 16 * 0.375 // 4 * 4)
    while s < end - silence:
        part = (s - start) / (bars * 16)
        song.hits += [(s, "snare", 0.2 + 0.75 * part), (s, "clap", 0.5 * part)]
        s += 4 if part < 0.5 else 2 if part < 0.75 else 1 if part < 0.88 else 0.5
    song.stutters.append((end - silence - 4, 4, 1))
    song.drops.append((end - silence, silence))
    song.hits += [(end - 2, "chant", 1.0), (end, "impact", 1.0), (end, "crash", 1.0)]


def fake(song, w, name, first, bars, p, rng, nth):
    """The drop starts, chokes, and leaves a gap before the real one."""
    lay(song, w, name, {"chords", "lead", "bass", "sample"}, first, 0, rng, p)
    write_drums(song, rng, p, first * 16, 0, 8, w.kicks[0], False)
    lay(song, w, name, {"vox"}, first + 1, 1, rng, p)
    end = (first + bars) * 16
    song.tape.append((first * 16 + 12, 4))
    song.drops.append((end - 6, 6))
    song.hits += [(end - 2, "chant", 1.0), (end, "impact", 1.0)]


def drop(song, w, name, first, bars, p, rng, nth):
    for i in range(bars):
        stage = min(3, i // 2 + (1 if nth > 1 else 0) + (1 if name == "C" else 0))
        on = {"bass"}.union(*STAGES[: stage + 1])
        if i % 8 in (4, 5):                          # pull the main chords out so the return hits
            on -= {"chords2", "sub_chords"} if i % 8 == 5 else {"pad"}
        lay(song, w, name, on, first + i, i, rng, p, stage)
        at = (first + i) * 16
        write_drums(song, rng, p, at, i, bars, w.kicks[i % 4], stage >= 2)
        if "hats2" in on:
            song.hits += [(at + s, "hat", .35) for s in range(1, 16, 2)]
        if i % 4 == 0:
            song.hits.append((at, "chant", .8))
        if i % 4 == 3 and i != bars - 1:
            if rng.random() < p["stutter"]:
                song.stutters.append((at + 12, 4, int(rng.choice([1, 2]))))
            else:
                song.holes.append((at + 12, 4))
        elif i % 4 == 1 and rng.random() < 0.5:
            song.holes.append((at + 14, 2))


def strip(song, w, name, first, bars, p, rng, nth):
    """808 out front, with only scraps of melody."""
    for i in range(bars):
        lay(song, w, name, {"bass", "vox"} | ({"sample"} if i % 2 else {"runs"}), first + i, i, rng, p, 3)
        write_drums(song, rng, p, (first + i) * 16, i, bars, w.kicks[i % 4], True)


def verse(song, w, name, first, bars, p, rng, nth):
    for i in range(bars):
        on = {"bass", "chords", "arp_r"} | ({"counter"} if i >= 2 else set()) | ({"chords2", "pad"} if i >= 4 else set())
        on |= {"vox"} if i % 4 == 3 else set()
        if i >= 6:
            on |= {"swell", "arp_l"}
        on |= {"lead"} if i >= 4 else {"solo_hook"}
        lay(song, w, name, on, first + i, i, rng, p, min(2, i // 3))
        write_drums(song, rng, p, (first + i) * 16, i, bars, w.kicks[i % 4], False)


def breakdown(song, w, name, first, bars, p, rng, nth):
    """Everything drops to real instruments in the new key."""
    for i in range(bars):
        b, at = i % 4, (first + i) * 16
        chord = w.chords[b]
        for k in range(8):
            song.notes.append(("solo", "piano", at + k * 2, 3, [chord[(0, 2, 1, 3, 2, 1, 3, 2)[k]] + (12 if k > 3 else 0)]))
        song.notes.append(("solo", "piano", at, 16, [chord[0] - 12]))
        for s, ln, d in w.leads[b]:
            song.notes.append(("solo2", "violin", at + s, ln, [w.note(d)]))
        lay(song, w, name, {"pad"} | ({"vox"} if i >= 2 else set()), first + i, i, rng, p)


def edm(song, w, name, first, bars, p, rng, nth):
    song.edm.append((first, bars))
    for i in range(bars):
        b, at = i % 4, (first + i) * 16
        chord, low = w.chords[b], w.low[b]
        song.hits += [(at + s, "kick", 1.0) for s in (0, 4, 8, 12)] + [(at + s, "open", .9) for s in (2, 6, 10, 14)]
        song.hits += [(at + s, "clap", .9) for s in (4, 12)] + [(at + s, "hat", .6) for s in range(16)]
        for s, ln in ((0, 3), (3, 3), (6, 4), (10, 2), (12, 4)):
            song.notes.append(("chords", "punch_chord", at + s, ln, chord))
            song.notes.append(("sub_chords", "hoover", at + s, ln, [chord[0], chord[-1]]))
        song.bass += [(at + s, 2, low, None) for s in (2, 6, 10, 14)]
        on = {"octave", "pad", "arp_l"} | ({"lead", "arp_r", "vox"} if i >= 2 else set())
        on |= {"harmony", "counter", "runs"} if i >= 4 else set()
        lay(song, w, name, on, first + i, i, rng, p)
        fill(song, at, i, bars)


def dubstep(song, w, name, first, bars, p, rng, nth):
    riffs = [((0, 3), (3, 2), (6, 2), (10, 2), (12, 4)), ((0, 2), (2, 1), (4, 3), (8, 1), (9, 1), (10, 1), (12, 4))]
    for i in range(bars):
        b, at = i % 4, (first + i) * 16
        low = w.low[b]
        song.hits += [(at, "kick", 1.0), (at + 6, "kick", .9), (at + 8, "snare", 1.0), (at + 8, "clap", 1.0)]
        song.hits += [(at + s, "hat", .6) for s in range(0, 16, 2)]
        for s, ln in riffs[b % 2]:
            song.notes.append(("growl", "growl", at + s, ln, [low + (24 if s in (3, 10, 4) else 12)]))
        song.bass += [(at, 6, low, None), (at + 6, 2, low, None), (at + 10, 6, low, low + 12 if b == 3 else None)]
        on = {"pad"} | ({"octave", "vox"} if i >= 2 else set()) | ({"lead", "chords2", "swell"} if i >= 4 else set())
        lay(song, w, name, on | ({"runs"} if i % 4 == 3 else set()), first + i, i, rng, p)
        fill(song, at, i, bars)


def metal(song, w, name, first, bars, p, rng, nth):
    for i in range(bars):
        b, at = i % 4, (first + i) * 16
        low = w.low[b]
        chug = [0, 1, 3, 4, 6, 8, 9, 11, 12, 14] if b % 2 == 0 else [0, 2, 3, 5, 6, 8, 10, 11, 13, 14, 15]
        for s in chug:
            song.notes.append(("guitar", "guitar", at + s, 1 if s % 4 else 2, [low + 12]))
            song.hits.append((at + s, "kick", 1.0 if s % 4 == 0 else .75))
        song.hits += [(at + s, n, v) for s in (4, 12) for n, v in (("snare", 1.0), ("clap", .7))]
        song.hits += [(at + s, "open", .7) for s in range(0, 16, 4)]
        song.bass += [(at, 8, low, None), (at + 8, 8, low, None)]
        for s, ln, d in w.leads[b]:
            song.notes.append(("lead", "guitar_lead", at + s, ln, [w.note(d)]))
        on = {"pad"} | ({"harmony", "swell"} if i >= 2 else set()) | ({"arp_r", "chords2"} if i >= 4 else set())
        lay(song, w, name, on, first + i, i, rng, p)
        fill(song, at, i, bars)


def dnb(song, w, name, first, bars, p, rng, nth):
    """Double-time drum and bass section."""
    for i in range(bars):
        b, at = i % 4, (first + i) * 16
        low = w.low[b]
        song.hits += [(at, "kick", 1.0), (at + 10, "kick", 1.0)] + ([(at + 7, "kick", .7)] if b % 2 else [])
        song.hits += [(at + s, "snare", 1.0) for s in (4, 12)] + [(at + s, "snare", .28) for s in (7, 9, 15)]
        song.hits += [(at + s, "hat", .8 if s % 4 == 2 else .45) for s in range(16)] + [(at + 2, "open", .5)]
        song.bass += [(at, 6, low, None), (at + 6, 4, low, None), (at + 10, 6, low, low + 12 if b % 2 else None)]
        on = {"pad", "arp_l", "vox"} | ({"lead", "sub_chords"} if i >= 2 else set())
        on |= {"counter", "octave", "sample"} if i >= 4 else set()
        lay(song, w, name, on, first + i, i, rng, p)
        fill(song, at, i, bars)


def fill(song, at, i, bars):
    if i % 4 == 0:
        song.hits += [(at, "chant", .9), (at, "crash", .8)]
    if i % 4 == 3:
        song.stutters.append((at + 12, 4, 1 if i == bars - 1 else 2))


SECTIONS = {f.__name__: f for f in (intro, outro, build, fake, drop, strip, verse, breakdown, edm, dubstep, metal, dnb)}


def write_drums(song, rng, p, at, i, bars, kicks, extra):
    for s in kicks:
        song.hits.append((at + s, "kick", 1.0 if s == 0 else 0.85))
    song.hits += [(at + 8, "clap", 1.0), (at + 8, "snare", 0.8)]
    if i % 2 and rng.random() < 0.5:
        song.hits.append((at + 15, "snare", 0.35))
    base = {0: range(0, 16, 2), 1: [0, 2, 3, 6, 8, 10, 11, 14], 2: [0, 3, 4, 6, 8, 10, 12, 14]}[p["hat"]]
    for s in base:
        song.hits.append((at + s, "hat", 0.9 if s % 4 == 0 else 0.6))
    if rng.random() < p["busy"]:                      # triplet or 32nd roll
        s0, div = (12, 4 / 6) if rng.random() < .5 else (6, 0.5)
        for k in range(int(round((4 if s0 == 12 else 2) / div))):
            song.hits.append((at + s0 + k * div, "hat", 0.4 + 0.07 * k))
    for s in ((2, 10) if extra else (10,)):
        song.hits.append((at + s, "open", 0.6))
    if i >= bars - 2:                                 # snare roll into the next section
        start, div = (8, 1) if i == bars - 2 else (8, 0.5)
        for k in range(int(8 / div)):
            song.hits.append((at + start + k * div, "snare", 0.25 + 0.5 * k * div / 8))
