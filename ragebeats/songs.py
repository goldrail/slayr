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
    """The rack: a piano, two or three synths copying its chords, a digital lead, a 3-oscillator bass, a pluck, an arp."""
    return {
        "piano": part("PIANO", .7, cut=130),
        "keys": part("EPIANO", .65, cut=130),
        "chords": part("chord", .7, ["squash"], cut=170, drive=p["chord_drive"]),
        "saws": part("SAWS", .5, cut=220),
        "wide": part("SAWS", .34, cut=600),                                   # the same chords an octave up
        "air": part("pad", .36, cut=260),
        "lead": part("lead", .95, ["delay"], cut=300, drive=p["lead_drive"]),
        "digital": part("DIGITAL", .7, ["delay"], cut=300),
        "octave": part("DIGITAL", .32, ["delay"], pan=.3, cut=600),
        "top": part("pluck", .4, ["delay"], pan=-.3, cut=600),
        "arp": part("pluck", .3, ["delay"], pan=.3, cut=500),
        "plug": part("pluck", .36, pan=-.25, cut=350),
        "osc": part("OSC3", .42, cut=110),
        "guitar": part("GUITAR", .7, cut=120),
        "strings": part("STRINGS", .4, cut=260),
    }


def clips(lp, late=False):
    lead = lp.lead2 if late else lp.lead
    up = lambda notes: [(s, ln, m + 12 if m <= 88 else m) for s, ln, m in notes]
    full, thin = lp.voicing(), lp.thin()
    return {"piano": full, "keys": full, "chords": full, "saws": full, "wide": up(thin), "air": thin, "lead": lead, "digital": lead,
            "octave": up(lead), "top": lp.top, "arp": lp.arp, "plug": lp.plug, "osc": lp.osc, "strings": thin,
            "guitar": [(s, ln, lp.low(d) + 12) for s, ln, d in lp.chords]}


CONCEPTS = {
    #          chord style    who plays chords        who sings the hook   what joins later      who plays the quiet part
    "guitar": ("roll", "stab", "guitar chords", "lead", "saws octave", "guitar air"),
    "piano": ("roll", "roll", "piano chords", "lead", "saws top", "piano"),
    "stab": ("stab", "roll", "chords saws", "digital", "wide plug", "keys air"),
    "keys": ("roll", "stab", "keys saws", "digital", "wide arp", "keys strings"),
    "arp": ("roll", "roll", "chords air", "lead", "saws arp", "piano air"),
}


def section(name, bars, first, second=None, loop="A", bass=None, drums=(None,), gain=1.0, key=0, **more):
    """`first` plays in the first half, `second` is what the other half plays. Drums can change halfway too."""
    halves = [list(dict.fromkeys(x.split())) for x in (first, second or first)]
    return dict(name=name, bars=bars, halves=halves, loop=loop, bass=bass, drums=[drums[0], drums[-1]], gain=gain, key=key, **more)


def arrange(p, rng):
    kind = p["concept"]
    _, _, chords, hook, extra, quiet = CONCEPTS[kind]
    core = f"{chords} osc {hook}"
    intro = section("intro", 8, quiet, f"{quiet} {hook}", gain=.8, opens=True, tension=True, hush=8)
    drop = section("drop", 8, core, f"{core} {extra.split()[0]}", bass="main", drums=("groove", "full"), gain=.94, hit=True)
    more = section("drop 2", 8, f"{core} {extra}", f"{core} {extra} wide", bass="jump", drums=("full", "follow"), gain=.97, hit=True)
    other = section("switch", 8, f"{chords} osc {hook}", f"{chords} osc {hook} {extra.split()[1]}", loop="B", bass="jump", drums=("bounce", "full"), gain=.94, hit=True)
    strip = section("verse", 8, f"{chords.split()[0]} osc plug", f"{chords.split()[0]} osc plug {hook}", bass="main", drums=("follow", "bounce"), gain=.88)
    down = section("breakdown", 8, f"{quiet} {hook}", f"{quiet} {hook} top", bass="sub", bass_from=4, drums=(None, "light"), gain=.8)
    build = section("build", 8, f"{quiet} plug", f"{chords} plug {hook} wide", gain=.85, build=True, hush=8)
    top = f"{core} {extra} wide octave"
    climax = section("climax", 8, top, f"{top} top", bass="hard", drums=("double", "full"), gain=1.0, hit=True)
    last = section("climax 2", 8, f"{top} top arp", loop="B", bass="jump", drums=("full", "double"), gain=1.0, hit=True)
    out = section("outro", 4, f"{quiet} {hook}", gain=.7, ends=True)
    orders = {
        "guitar": [intro, drop, other, more, down, build, climax, last, out],
        "piano": [intro, drop, more, strip, other, down, build, climax, last, out],
        "stab": [drop | dict(name="open", halves=[drop["halves"][0]] * 2, bars=4, drums=["hats", "hats"], bass=None, gain=.8, hit=False, hush=8),
                 drop, strip, other, more, down, build, last, climax, out],
        "keys": [intro, drop, strip, more, other, down, build, climax, last, out],
        "arp": [intro, drop, other, strip, down, build, last, climax, out],
    }
    return orders[kind]


def compose(p, seed):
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
