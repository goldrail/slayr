"""Turns one loop into a song: mute and bring back parts, build up once, and make the climax the biggest moment."""
from dataclasses import dataclass, field
import numpy as np
from .loop import write_loop


@dataclass
class Beat:
    bpm: int
    tune: float
    loop: object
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
        "body": part("chord", .5, cut=160, drive=2),
        "air": part("pad", .42, cut=260),
        "lead": part("lead", .85, ["delay"], cut=300, drive=p["lead_drive"]),
        "double": part("lead", .4, ["delay"], pan=.35, cut=500, drive=3),
        "arp": part("pluck", .36, ["delay"], pan=-.35, cut=500),
        "guitar": part("GUITAR", .8, cut=110, drive=0),
    }


def clips(lp):
    guitar = [(s, ln, lp.low(d) + 12) for s, ln, d in lp.chords]
    return {"chords": lp.stack(), "body": lp.stack(False), "air": lp.stack(False), "lead": lp.lead,
            "double": [(s, ln, m + 12 if m <= 88 else m) for s, ln, m in lp.lead], "arp": lp.arp, "guitar": guitar}


def section(name, bars, parts, bass=None, drums=None, gain=1.0, key=0, **more):
    return dict(name=name, bars=bars, parts=parts.split(), bass=bass, drums=drums, gain=gain, key=key, **more)


def arrange(p, rng):
    """The order of events follows the energy: tease, drop, change something, take it all away, build, climax, out."""
    up = p["key_jump"]
    opening = {"lead": section("intro", 4, "lead air", gain=.42, opens=True),
               "chords": section("intro", 8, "chords lead", gain=.5, opens=True, hush=4),
               "cold": section("intro", 4, "chords body lead", drums="light", gain=.62, hush=4)}[p["opening"]]
    out = [opening]
    if p["opening"] == "lead":
        out.append(section("tease", 4, "chords lead", drums="light", gain=.6, hush=4))
    out += [section("drop", 8, "chords body lead", "main", "groove", .9, hit=True),
            section("verse", 8, "body arp" if rng.random() < .5 else "chords arp", "main", "groove", .72),
            section("drop 2", 8, "chords body lead arp", "switch", "groove", .92)]
    out += [section("breakdown", 8 if p["bpm"] > 155 else 4, "air lead", gain=.46),
            section("build", 8, "chords lead", gain=.7, build=True, hush=4)]
    climax = "chords body lead double arp" + (" guitar" if p["guitar"] else "")
    out += [section("climax", 8, climax, "main", "fast", 1.0, up, hit=True),
            section("climax 2", 8, climax, "switch", "groove" if rng.random() < .4 else "fast", 1.0, up),
            section("outro", 4, "air lead", gain=.4, key=up, ends=True)]
    return out


def compose(p, seed):
    rng = np.random.default_rng(seed)
    loop = write_loop(p, rng)
    beat = Beat(p["bpm"], p["tune"], loop, make_parts(p), arrange(p, rng))
    used = {x for s in beat.sections for x in s["parts"]}
    beat.parts = {k: v for k, v in beat.parts.items() if k in used}
    return beat
