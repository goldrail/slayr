"""Arranges two loops in 8 bar blocks, muting and swapping parts, the way Slayr's own project files are laid out."""
from dataclasses import dataclass, field
import numpy as np
from .loop import write_loop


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


def part(role, level, fx=(), pan=0.0, cut=150, drive=0):
    return dict(role=role, level=level, fx=tuple(fx), pan=pan, cut=cut, drive=drive)


def make_parts(p):
    """The rack. `twin` parts are played twice, a hair apart, one in each ear. That's where the width comes from."""
    return {
        "piano": part("PIANO", .6, cut=130),
        "keys": part("EPIANO", .55, cut=130),
        "tune": part("PIANO", .9, cut=200),                                   # the hook on piano, so it's there from the first second
        "bells": part("EPIANO", .8, ["twin"], cut=250),
        "chords": part("chord", .7, ["squash", "twin"], cut=170, drive=p["chord_drive"]),
        "saws": part("SAWS", .55, ["twin"], cut=220),
        "wide": part("SAWS", .34, ["twin"], cut=600),
        "air": part("pad", .3, ["twin"], cut=260),
        "lead": part("lead", 1.2, ["delay"], cut=300, drive=p["lead_drive"]),
        "digital": part("DIGITAL", 1.05, ["delay"], cut=300),
        "octave": part("DIGITAL", .34, ["delay", "twin"], cut=600),
        "top": part("pluck", .36, ["delay"], pan=-.4, cut=600),
        "cluster": part("pluck", .46, ["twin", "crush"], cut=450),
        "leap": part("pluck", .4, ["delay"], pan=.5, cut=500),
        "drone": part("GRIT", .4, ["twin"], cut=130),
        "osc": part("OSC3", .42, cut=110),
        "guitar": part("GUITAR", .7, cut=120),
        "riff": part("GUITAR", .75, cut=120),
        "strings": part("STRINGS", .4, ["twin"], cut=260),
    }


def clips(lp, late=False):
    if lp.custom:
        return lp.custom
    lead = lp.lead2 if late else lp.lead
    up = lambda notes: [(s, ln, m + 12 if m <= 88 else m) for s, ln, m in notes]
    held, thin = lp.voicing(), lp.thin()
    cut = held if lp.kind == "stab" else lp.chop                             # synths play the chords chopped, piano holds them
    return {"piano": held, "keys": held, "chords": cut, "saws": cut, "wide": up(cut), "air": thin,
            "tune": lead, "bells": lead, "lead": lead, "digital": lead, "octave": up(lead), "top": lp.top,
            "cluster": lp.cluster, "leap": lp.leap, "drone": lp.drone, "osc": lp.osc, "strings": [(s, 1, m) for s, _, m in cut],
            "guitar": [(s, ln, lp.low(d) + 12) for s, ln, d in lp.chords],
            "riff": [(s, 1.3 if k % 5 else 2.8, lp.low(lp.at(s)[2]) + 12) for k, s in enumerate(sorted({x[0] for x in cut}))]}


# who made it their thing: waera (bouncy saws, clean tune), M8I (texture and tension), Chris Marek (metal guitar)
CONCEPTS = {
    #          chords, switch   who plays the chords    hook       what joins later    the quiet part      hook in the quiet part
    "guitar": ("roll", "stab", "riff saws", "lead", "cluster leap", "guitar air", "bells"),
    "waera": ("roll", "stab", "saws chords", "digital", "strings leap", "piano", "tune"),
    "texture": ("roll", "roll", "drone chords", "digital", "cluster leap", "drone air", "bells"),
    "piano": ("roll", "roll", "saws piano", "lead", "cluster top", "piano", "tune"),
    "stab": ("stab", "roll", "chords saws", "lead", "leap strings", "keys air", "tune"),
}


def section(name, bars, first, second=None, loop="A", bass=None, drums=(None,), gain=1.0, key=0, **more):
    """`first` plays in the first half, `second` is what the other half plays. Drums can change halfway too."""
    halves = [list(dict.fromkeys(x.split())) for x in (first, second or first)]
    return dict(name=name, bars=bars, halves=halves, loop=loop, bass=bass, drums=[drums[0], drums[-1]], gain=gain, key=key, **more)


def arrange(p, rng):
    kind = p["concept"]
    _, _, chords, hook, extra, quiet, soft = CONCEPTS[kind]
    one, two = extra.split()
    core = f"{chords} osc {hook}"
    drive = "double" if p["drive"] else "full"
    intro = section("intro", 8, f"{quiet} {soft}", f"{quiet} {soft} {hook} {one}", gain=.95, tension=True, hush=4)
    drop = section("drop", 8, f"{core} {one}", f"{core} {extra}", bass="main", drums=(drive, "full"), gain=.94, hit=True, texture=1)
    more = section("drop 2", 8, f"{core} {extra}", f"{core} {extra} wide", bass="jump", drums=("full", drive), gain=.97, hit=True, texture=2)
    other = section("switch", 8, f"{core} {two}", f"{core} {extra}", loop="B", bass="jump", drums=("bounce", "full"), gain=.94, hit=True, texture=1)
    verse = section("verse", 8, f"{chords} osc {two}", f"{chords} osc {two} {soft}", bass="sub", drums=("follow", "bounce"), gain=.9, texture=1)   # room to rap
    down = section("breakdown", 8, f"{quiet} {soft}", f"{quiet} {soft} {two}", bass="sub", bass_from=4, drums=(None, "light"), gain=.9, texture=1)
    build = section("build", 8, f"{quiet} {soft} {one}", f"{core} {soft} wide", gain=.9, build=True, hush=8)
    top = f"{core} {extra} wide octave"
    climax = section("climax", 8, top, f"{top} top", bass="hard", drums=("double", "full"), gain=1.0, hit=True, texture=2)
    last = section("climax 2", 8, f"{top} top", loop="B", bass="jump", drums=("full", "double"), gain=1.0, hit=True, texture=2)
    out = section("outro", 4, f"{quiet} {soft}", gain=.85, ends=True)
    short = section("open", 4, f"{quiet} {soft} {hook}", gain=.95, tension=True, hush=4)
    orders = {
        "guitar": [intro, drop, other, verse, more, down, build, climax, last, out],
        "waera": [short, drop, more, verse, other, down, build, climax, last, out],
        "texture": [intro, drop, verse, more, other, down, build, last, climax, out],
        "piano": [intro, drop, other, verse, down, build, last, climax, out],
        "stab": [short, drop, verse, other, more, down, build, climax, last, out],
    }
    return orders[kind]


def compose(p, seed):
    if p["concept"] == "melodic":
        from .melodic import compose_melodic
        return compose_melodic(p, seed)
    from .blueprints import BLUEPRINTS, compose_blueprint
    from .dirty import DIRTY
    if p["concept"] in {**BLUEPRINTS, **DIRTY}:
        return compose_blueprint(p, seed)
    rng = np.random.default_rng(seed)
    first, second = CONCEPTS[p["concept"]][:2]
    one = write_loop(p, rng, first)
    two = write_loop(p, rng, second)
    while [d for *_, d in two.chords] == [d for *_, d in one.chords]:          # the switch has to go somewhere new
        two = write_loop(p, rng, second)
    beat = Beat(p["bpm"], p["tune"], {"A": one, "B": two}, make_parts(p), arrange(p, rng))
    used = {x for s in beat.sections for h in s["halves"] for x in h}
    beat.parts = {k: v for k, v in beat.parts.items() if k in used}
    return beat
