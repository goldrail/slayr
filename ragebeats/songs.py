"""Turns two loops into a song that keeps changing.

Slayr's own project files work in 8-bar blocks: nearly every block swaps the drums, the 808 or the melody, and something
new comes in halfway. Each beat here follows a different concept, with its own instruments and its own order of events.
"""
from dataclasses import dataclass, field
import numpy as np
from .loop import chop, write_loop


@dataclass
class Beat:
    bpm: int
    tune: float
    loops: dict
    parts: dict
    sections: list = field(default_factory=list)

    @property
    def steps(self):
        return sum(s["bars"] for s in self.sections) * 16


def part(role, level, fx=(), pan=0.0, cut=200, drive=2):
    return dict(role=role, level=level, fx=tuple(fx), pan=pan, cut=cut, drive=drive)


def make_parts(p):
    return {
        "chords": part("chord", .8, ["squash"], cut=190, drive=p["chord_drive"]),
        "body": part("chord", .5, cut=170, drive=2),
        "stab": part("pluck", .4, cut=700, drive=3),                          # the chords again, short and an octave up
        "air": part("pad", .42, cut=260),
        "lead": part("lead", .85, ["delay"], cut=300, drive=p["lead_drive"]),
        "double": part("lead", .4, ["delay"], pan=.35, cut=500, drive=3),
        "counter": part("lead", .5, ["delay"], pan=-.4, cut=400, drive=3),
        "arp": part("pluck", .34, ["delay"], pan=-.3, cut=500),
        "plug": part("pluck", .36, pan=.3, cut=350),
        "low": part("chord", .7, ["squash"], cut=130, drive=14),              # the chopped loop
        "guitar": part("GUITAR", .8, cut=110, drive=0),
        "solo": part("SOLO", .6, ["delay"], cut=300, drive=0),
        "strings": part("STRINGS", .55, cut=220, drive=0),
        "shiver": part("TREMOLO", .45, cut=300, drive=0),
        "piano": part("PIANO", .6, cut=160, drive=3),
        "vox": part("VOX", .4, ["delay"], pan=.2, cut=350, drive=0),
    }


def clips(lp, late=False):
    """Every part's notes for one pass of the loop. The second pass (`late`) has a different ending."""
    lead = lp.lead2 if late else lp.lead
    guitar = [(s, ln, lp.low(d) + 12) for s, ln, d in lp.chords]
    up = lambda notes: [(s, ln, m + 12 if m <= 88 else m) for s, ln, m in notes]
    thin = lp.stack(False)
    return {"chords": lp.stack(), "body": thin, "stab": [(s, 1, m) for s, _, m in up(thin)], "air": thin, "lead": lead, "double": up(lead),
            "counter": lp.counter, "arp": lp.arp, "plug": lp.plug, "low": [(s, ln, m - 12) for s, ln, m in lp.stack()],
            "guitar": guitar, "solo": lead, "strings": thin, "shiver": up(thin), "piano": thin + [(s, ln, lp.low(d) + 12) for s, ln, d in lp.chords],
            "vox": [(s, min(ln, 2), m - 12) for s, ln, m in lp.counter]}


CONCEPTS = {
    # who plays the intro, who joins late, who carries the quiet part, who only shows up at the climax
    "guitar": dict(intro="guitar lead", join="solo", quiet="guitar air", top="guitar solo double", drums=["half", "broken"]),
    "strings": dict(intro="piano lead", join="strings", quiet="strings piano", top="strings shiver double", drums=["broken", "bounce"]),
    "club": dict(intro="arp air lead", join="vox", quiet="air arp", top="shiver double vox", drums=["club", "bounce"]),
    "chop": dict(intro="chords lead", join="vox", quiet="air vox", top="vox double guitar", drums=["half", "club"]),
    "glide": dict(intro="plug piano lead", join="plug", quiet="piano air", top="plug shiver double vox", drums=["bounce", "club"]),
}


def section(name, bars, first, second=None, loop="A", bass=None, drums=(None,), gain=1.0, key=0, **more):
    """`first` plays in the first half, `second` is what the other half plays. Drums can change halfway too."""
    first = first.split()
    halves = [list(dict.fromkeys(first)), list(dict.fromkeys((second or " ".join(first)).split()))]
    return dict(name=name, bars=bars, halves=halves, loop=loop, bass=bass, drums=[drums[0], drums[-1]], gain=gain, key=key, **more)


def arrange(p, rng):
    kind, up = p["concept"], p["key_jump"]
    c = CONCEPTS[kind]
    a, b = c["drums"]
    join, q = c["join"], c["quiet"]
    top = "chords body lead stab arp " + c["top"]
    intro = section("intro", 8, c["intro"], c["intro"] + " body " + join, drums=(None, "hats"), gain=.55, opens=True)
    lift = section("lift", 4, "chords body lead", gain=.6, build=True, hush=2)
    drop = section("drop", 8, "chords body air lead stab", "chords body air lead stab arp " + join, bass="main", drums=("groove", "full"), gain=.88, hit=True)
    verse = section("verse", 8, "plug body arp", "plug body arp counter air", bass="switch", drums=("bounce", b), gain=.76)
    switch = section("switch", 8, "chords body air lead plug", "chords body air lead plug counter " + join, loop="B", bass="jump", drums=(a, "full"), gain=.9, hit=True)
    chopped = section("chop", 8, "low vox body", "low vox body lead stab", loop="C", bass="main", drums=("half", "groove"), gain=.92, hit=True)
    again = section("drop 2", 8, "chords body lead counter stab", "chords body lead counter stab arp double", bass="hard", drums=("full", a), gain=.94, hit=True)
    down = section("breakdown", 8, q, q + " lead counter", bass="sub", bass_from=4, drums=(None, "light"), gain=.55, loop=str(rng.choice(["A", "B"])))
    build = section("build", 8, q.split()[0] + " lead", "chords body lead stab " + c["top"], gain=.8, build=True, hush=4)
    climax = [section("climax", 8, top, top + " counter", bass="hard", drums=("rush", "club"), gain=1.0, key=up, hit=True),
              section("climax 2", 8, top + " counter", loop="B", bass="jump", drums=("full", "rush"), gain=1.0, key=up, hit=True)]
    fake = section("fakeout", 4, "low guitar body vox", loop="C", bass="main", drums=("half",), gain=.95, hit=True, key=up)
    fade = section("outro", 4, q + " lead", gain=.42, key=up, ends=True)
    if kind == "guitar":                       # slow burn, then a half-time guitar punch before the climax
        return [intro, lift, drop, switch, verse, again, down, build, fake, *climax, fade]
    if kind == "strings":                      # long intro with no drums at all, one huge second half
        intro["drums"] = [None, None]
        early = section("intro 2", 8, "piano strings lead", "piano strings lead counter air", gain=.6, drums=(None, "light"))
        return [intro, early, lift, again, switch, verse, down, build, *climax, fade]
    if kind == "club":                         # opens on the drop, takes it away, and ends on a dead stop
        cold = section("cold open", 4, "chords body lead stab arp", bass="main", drums=("club",), gain=.85, hit=True, hush=4)
        return [cold, intro, lift, drop, verse, switch, down, build, *climax]
    if kind == "chop":                         # drums from the first second, and the chopped loop takes over twice
        first = section("open", 8, "low vox", "low vox lead", loop="C", drums=("light", "groove"), gain=.6, opens=True, hush=2)
        last = section("chop 2", 8, "low vox guitar body", "low vox guitar body lead double", loop="C", bass="main", drums=("half", "rush"), gain=1.0, key=up, hit=True)
        return [first, drop, chopped, verse, down, build, climax[0], last, climax[1], fade]
    quick = section("open", 8, "plug piano", "plug piano counter air", bass="sub", bass_from=4, drums=("hats", "bounce"), gain=.6)
    small = section("lift 2", 4, "chords lead stab", loop="B", gain=.65, build=True, hush=2)
    return [quick, switch, verse, small, again, down, build, *([fake] if p["fakeout"] else []), *climax[::-1], fade]


def compose(p, seed):
    rng = np.random.default_rng(seed)
    a = write_loop(p, rng)
    b = write_loop(p, rng, "long" if p["motion"] == "swap" else "swap", second=True)
    beat = Beat(p["bpm"], p["tune"], {"A": a, "B": b, "C": chop(a)}, make_parts(p), arrange(p, rng))
    used = {x for s in beat.sections for h in s["halves"] for x in h}
    beat.parts = {k: v for k, v in beat.parts.items() if k in used}
    return beat
