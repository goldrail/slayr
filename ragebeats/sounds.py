"""Chooses synth presets by measured character, and never reuses one from an earlier beat."""
import json
import re
from pathlib import Path
import numpy as np

BANK = json.loads((Path(__file__).parent / "presets.json").read_text())
CORNY = re.compile(r"chip|8.?bit|nes\b|game|toy|happy|flute|whistle|harp|marimba|xylo|glock|kalimba|music ?box|accord|banjo|sitar|"
                   r"clav|harpsi|piano|organ|choir|brass|trumpet|sax|violin|orchest|panpipe|andes|celest|vibra|steel|jazz|funk|"
                   r"popcorn|bells?\b|soundscape|theme|bagpipe|string|winds/|brass/|mallets/|bells/|guitars/|drip|duck|cat|laugh|template|init|tutorial|mpe|split|arp|seq", re.I)
# role: allowed range for each measurement (bright is log2 of the spectral centre in Hz)
ROLES = {
    "lead": dict(tuned=(.8, 1), attack=(0, .04), sustain=(.35, 1), bright=(9.8, 12.2), steady=(.93, 1), tail=(0, .25)),
    "pluck": dict(tuned=(.75, 1), attack=(0, .03), sustain=(0, .4), bright=(9.5, 12.2), steady=(.9, 1), tail=(0, .3)),
    "saw": dict(tuned=(.85, 1), attack=(0, .05), sustain=(.45, 1), bright=(10.3, 12.4), wide=(.12, 9), steady=(.9, 1), tail=(0, .3)),
    "pulse": dict(tuned=(.8, 1), attack=(0, .05), sustain=(.4, 1), bright=(8.4, 11), steady=(.9, 1), tail=(0, .25)),
    "texture": dict(tuned=(.35, .97), attack=(0, .2), sustain=(.3, 1), bright=(9.8, 12.8), moving=(.12, 9)),
    "pad": dict(tuned=(.8, 1), attack=(.05, .7), sustain=(.5, 1), bright=(8.8, 11.4), wide=(.15, 9)),
    "noise": dict(tuned=(0, .45), bright=(10.2, 13.5), moving=(.1, 9)),
}
AXES = ("bright", "noisy", "attack", "sustain", "moving", "wide", "low")
_all = np.array([[v[a] for a in AXES] for v in BANK.values()])
_mid, _spread = np.nanmedian(_all, axis=0), np.nanpercentile(_all, 90, axis=0) - np.nanpercentile(_all, 10, axis=0) + 1e-6


def fingerprint(name):
    return np.clip((np.array([BANK[name][a] for a in AXES]) - _mid) / _spread, -3, 3)


def candidates(role):
    rules = ROLES[role]
    return [n for n, v in BANK.items() if not CORNY.search(n) and not (role in ("lead", "saw") and "Basses/" in n) and all(lo <= v.get(k, -1) <= hi for k, (lo, hi) in rules.items())]


def choose(role, used, rng):
    """Shortlist at random, then take the one least like everything already used."""
    pool = [n for n in candidates(role) if n not in used]
    short = [pool[i] for i in rng.choice(len(pool), size=min(24, len(pool)), replace=False)]
    if not used:
        return short[0]
    old = np.array([fingerprint(u) for u in used if u in BANK])
    return max(short, key=lambda n: np.min(np.linalg.norm(old - fingerprint(n), axis=1)) + 0.3 * rng.random())
