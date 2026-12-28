"""Measures every usable Surge XT preset and writes ragebeats/presets.json.

Each preset plays the same note, then gets described by numbers: how bright, harsh, fast,
wide, unstable and in tune it is. The beat maker uses these to pick sounds that fit a style
and are far apart from each other.
"""
import json
import os
import subprocess
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ragebeats import surge
from ragebeats.dsp import SR

KEEP = ("Leads", "Plucks", "Polysynths", "Keys", "Pads", "Synths", "Chords", "Strings", "Bells", "Organs", "Vox", "Basses",
        "Brass", "Guitars", "Winds", "FX", "Atmospheres", "Ambiance", "Soundscapes", "Mallets")


def describe(x, midi):
    m = x.mean(axis=1)
    if np.abs(x).max() < 0.004 or not np.isfinite(x).all():
        return None
    env = np.sqrt(np.convolve(m ** 2, np.ones(441) / 441, "same"))[::441]
    k = 40
    held = m[int(.1 * SR): int(.75 * SR)]
    n = 2 ** 17
    mag = np.abs(np.fft.rfft(held * np.hanning(len(held)), n)) + 1e-12
    hz = np.fft.rfftfreq(n, 1 / SR)
    power = mag ** 2
    band = (hz > 40) & (hz < 14000)
    centroid = (hz[band] * mag[band]).sum() / mag[band].sum()
    flat = np.exp(np.log(power[band]).mean()) / power[band].mean()
    f0 = 440 * 2 ** ((midi - 69) / 12)
    on = np.zeros_like(band)
    for h in range(1, 60):                       # energy sitting on harmonics (or the octave below)
        on |= np.abs(hz - f0 / 2 * h) < 5 + 0.006 * f0 / 2 * h
    frames = [np.abs(np.fft.rfft(held[i: i + 2048] * np.hanning(2048))) for i in range(0, len(held) - 2048, 2048)]
    cents = [(np.arange(len(f)) * f).sum() / (f.sum() + 1e-9) for f in frames]
    peak = env.max()
    side = x[:, 0] - x[:, 1]
    return dict(bright=float(np.log2(centroid)), noisy=float(np.log10(flat + 1e-9)), tuned=float(power[on & band].sum() / power[band].sum()),
                attack=float(np.argmax(env > 0.7 * peak) / 100), sustain=float(env[60:75].mean() / peak),
                moving=float(np.std(cents) / (np.mean(cents) + 1e-9)), wide=float(side.std() / (2 * m.std() + 1e-9)),
                low=float(power[(hz > 20) & (hz < f0 * 0.8)].sum() / power.sum()), tail=float(env[k + 60:].mean() / peak))


def one(name):
    try:
        x = surge.play(name, [(0, .8, 57, 110)], 1.4)
        y = surge.play(name, [(0, .8, 57, 110)], 1.4)
        d = describe(x, 57)
        if d:
            d["steady"] = float(np.corrcoef(np.abs(np.fft.rfft(x.mean(1))), np.abs(np.fft.rfft(y.mean(1))))[0, 1])
        return name, d
    except Exception as e:                       # a preset that won't load is just skipped
        return name, None


def main():
    """Plugins and process pools don't mix, so this starts plain copies of itself and joins their results."""
    out = Path(__file__).resolve().parent.parent / "ragebeats" / "presets.json"
    names = [n for n in surge.presets() if any(part in KEEP for part in n.split("/")[:-1])]
    if len(sys.argv) > 2:
        i, n = int(sys.argv[1]), int(sys.argv[2])
        rows = {k: v for k, v in map(one, names[i::n]) if v}
        Path(sys.argv[3]).write_text(json.dumps(rows))
        os._exit(0)
    n = 3
    parts = [out.with_suffix(f".part{i}") for i in range(n)]
    jobs = [subprocess.Popen([sys.executable, __file__, str(i), str(n), str(parts[i])]) for i in range(n)]
    for j in jobs:
        j.wait()
    rows = {}
    for p in parts:
        rows.update(json.loads(p.read_text()))
        p.unlink()
    out.write_text(json.dumps({k: {a: round(b, 3) for a, b in v.items()} for k, v in sorted(rows.items())}, indent=0))
    print(len(names), "tried,", len(rows), "usable")


if __name__ == "__main__":
    main()
