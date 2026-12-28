"""Real players: tuned studio recordings in sounds/studio/ (built by tools/build_studio.py)."""
from functools import lru_cache
from pathlib import Path
import numpy as np
import soundfile as sf
from .dsp import SR, distort

ROOT = Path(__file__).resolve().parent.parent / "sounds" / "studio"


@lru_cache(None)
def _index(name):
    out = {}
    for f in sorted((ROOT / name).glob("*.flac")):
        out.setdefault(int(f.stem.split("_")[0]) / 100, []).append(f)
    return out


@lru_cache(256)
def _load(path):
    return sf.read(path, always_2d=True)[0]


def note(name, midi, dur, rng, release=0.12):
    """Play the nearest recording, retuned. Takes alternate so repeats aren't identical."""
    index = _index(name)
    near = sorted(index, key=lambda m: abs(m - midi))[:2]
    pick = near[0] if len(near) < 2 or abs(near[1] - midi) - abs(near[0] - midi) > 0.6 else near[int(rng.integers(2))]
    takes = index[pick]
    x = _load(takes[int(rng.integers(len(takes)))])
    ratio = 2 ** ((midi - pick + rng.normal(0, 0.025)) / 12)
    n = min(int((dur + release) * SR), int((len(x) - 2) / ratio))
    pos = np.arange(n) * ratio
    i = pos.astype(int)
    f = (pos - i)[:, None]
    y = x[i] * (1 - f) + x[i + 1] * f
    k = min(n, int(release * SR))
    y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    return y / (np.sqrt(np.mean(y[: SR // 4] ** 2)) + 1e-9) * 0.2


def _stack(*parts):
    out = np.zeros((max(len(x) for x, _ in parts), 2))
    for x, g in parts:
        out[: len(x)] += x * g
    return out


def _one(name, release=0.12):
    return lambda m, dur, rng, p: note(name, m, dur, rng, release)


def strings(m, dur, rng, p):
    if dur < 0.28 and m >= 55:
        return note("violin_short", m, dur, rng, 0.2)
    return note("strings_hi" if m >= 57 else "strings_lo", m, dur, rng, 0.2)


def tremolo(m, dur, rng, p):
    return note("tremolo_hi" if m >= 55 else "tremolo_lo", m, dur, rng, 0.2)


def violin(m, dur, rng, p):
    """Lead violin, with a short bowed attack doubled so fast lines still speak."""
    return _stack((note("violin", m, dur, rng, 0.1), 1.0), (note("violin_short", m, min(dur, 0.3), rng, 0.1), 0.5))


def brass(m, dur, rng, p):
    top = "trumpet_short" if dur < 0.3 else "trumpet"
    low = "trombone_short" if dur < 0.3 else "horn"
    return distort(_stack((note(top, m, dur, rng, 0.08), 1.0), (note(low, m - 12, dur, rng, 0.08), 0.7)), 5)


def orchestra_hit(m, dur, rng, p):
    """The classic stab, rebuilt from the real sections playing together."""
    d = max(dur, 0.35)
    return distort(_stack((note("trumpet_short", m, d, rng), .8), (note("trombone_short", m - 12, d, rng), .8),
                          (note("violin_short", m + 12, d, rng), .7), (note("strings_lo", m - 12, d, rng), .6)), 8)


PLAYERS = {}
if ROOT.exists():
    PLAYERS = {"strings": strings, "tremolo": tremolo, "violin": violin, "brass": brass, "orchestra_hit": orchestra_hit,
               "pizzicato": _one("pizzicato", 0.4), "flute": _one("flute", 0.1), "piano": _one("piano", 0.25),
               "harp": _one("harp", 0.9), "music_box": _one("vibes", 0.5), "church_organ": _one("church_organ", 0.15)}


def drum(name):
    """All takes of a recorded drum, or an empty list if the recordings aren't there."""
    return [_load(f) for f in sorted((ROOT / name).glob("*.flac"))]
