"""Chooses synth presets by measured character, and never reuses one from an earlier beat."""
import json
import re
from pathlib import Path
import numpy as np

BANK = json.loads((Path(__file__).parent / "presets.json").read_text())
CORNY = re.compile(r"chip|8.?bit|nes\b|game|toy|happy|flute|whistle|harp|marimba|xylo|glock|kalimba|music ?box|accord|banjo|sitar|"
                   r"clav|harpsi|piano|organ|choir|brass|trumpet|sax|violin|orchest|panpipe|andes|celest|vibra|steel|jazz|funk|"
                   r"popcorn|gliss|talk|circus|cute|solo|glass|sparkle|magic|drama|vowel|voice|bells?\b|soundscape|theme|bagpipe|string|winds/|brass/|mallets/|bells/|guitars/|drip|duck|cat|laugh|template|init|tutorial|mpe|split|arp|seq", re.I)
# role: allowed range for each measurement (bright is log2 of the spectral centre in Hz). `moving` is kept low on
# purpose: wobbles built into a preset run at their own tempo and make the whole beat feel out of time.
ROLES = {
    "chord": dict(tuned=(.85, 1), attack=(0, .03), sustain=(.5, 1), bright=(10.2, 12.4), steady=(.75, 1), moving=(0, .16), tail=(0, .3), noisy=(-12, -3), low=(0, .3), wide=(.12, 9)),
    "lead": dict(tuned=(.88, 1), attack=(0, .02), sustain=(.45, 1), bright=(10, 12.2), steady=(.85, 1), moving=(0, .14), tail=(0, .2), noisy=(-12, -3.5), low=(0, .25)),
    "pluck": dict(tuned=(.85, 1), attack=(0, .015), sustain=(0, .4), bright=(9.8, 12), steady=(.92, 1), tail=(0, .25), noisy=(-12, -3.5), low=(0, .25)),
    "pad": dict(tuned=(.88, 1), attack=(0, .12), sustain=(.5, 1), bright=(9, 11.2), steady=(.93, 1), moving=(0, .15), tail=(0, .3), noisy=(-12, -3.5), low=(0, .25)),
}
AXES = ("bright", "noisy", "attack", "sustain", "moving", "wide", "low")
_all = np.array([[v[a] for a in AXES] for v in BANK.values()])
_mid, _spread = np.nanmedian(_all, axis=0), np.nanpercentile(_all, 90, axis=0) - np.nanpercentile(_all, 10, axis=0) + 1e-6


def fingerprint(name):
    return np.clip((np.array([BANK[name][a] for a in AXES]) - _mid) / _spread, -3, 3)


def candidates(role):
    rules = ROLES[role]
    return [n for n, v in BANK.items() if not CORNY.search(n) and not (re.search(r"Basses/|FX/|Ambian|Chords/", n)) and all(lo <= v.get(k, -1) <= hi for k, (lo, hi) in rules.items())]


def choose(role, used, rng, memory=45):
    """Shortlist at random, then take the one least like what the last few beats used."""
    recent = used[-memory:]
    pool = [n for n in candidates(role) if n not in recent]
    while len(pool) < 5 and recent:                                  # a small role runs out, so forget the oldest first
        recent = recent[len(recent) // 2 + 1:]
        pool = [n for n in candidates(role) if n not in recent]
    short = [pool[i] for i in rng.choice(len(pool), size=min(10, len(pool)), replace=False)]
    old = np.array([fingerprint(u) for u in recent if u in BANK])
    if not len(old):
        return short[0]
    return max(short, key=lambda n: np.min(np.linalg.norm(old - fingerprint(n), axis=1)) + 0.5 * rng.random())
