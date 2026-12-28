"""Builds sounds/studio/ from the CC0 libraries VSCO-2-CE, VCSL and virtuosity_drums.

    python tools/build_studio.py <folder holding the three checkouts>

Trims each recording, works out its true pitch (the libraries number octaves differently),
and saves it as <instrument>/<midi pitch x100>_<take>.flac. Drum mics are mixed to one file per hit.
"""
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

SR = 44100
OUT = Path(__file__).resolve().parent.parent / "sounds" / "studio"
VS, VC, VD = "VSCO-2-CE", "VCSL", "virtuosity_drums/Samples"
PITCHED = {   # name: (folder, filename pattern, seconds to keep, (lowest, highest) plausible midi)
    "violin": (f"{VS}/Strings/Solo Violin/Arco Vib", r"_f\.", 4, (54, 100)),
    "violin_short": (f"{VS}/Strings/Violin Section/Spic", ".", 1, (54, 100)),
    "strings_hi": (f"{VS}/Strings/Violin Section/susVib", ".", 4, (54, 100)),
    "strings_lo": (f"{VS}/Strings/Cello Section/susvib", ".", 4, (35, 76)),
    "tremolo_hi": (f"{VS}/Strings/Viola Section/trem", ".", 4, (47, 88)),
    "tremolo_lo": (f"{VS}/Strings/Cello Section/trem", ".", 4, (35, 76)),
    "pizzicato": (f"{VS}/Strings/Violin Section/Pizz", ".", 1.2, (54, 100)),
    "trumpet": (f"{VS}/Brass/Trumpet/sus", ".", 3, (50, 90)),
    "trumpet_short": (f"{VS}/Brass/Trumpet/stac", ".", 1, (50, 90)),
    "trombone_short": (f"{VS}/Brass/Tenor Trombone/stac", ".", 1, (33, 74)),
    "horn": (f"{VS}/Brass/F Horn/sus", ".", 3, (33, 80)),
    "flute": (f"{VS}/Woodwinds/Flute/susvib", ".", 3, (58, 98)),
    "piano": (f"{VC}/Chordophones/Zithers/Grand Piano, Steinway B/NoSus", r"vl[34]", 3.5, (20, 109)),
    "harp": (f"{VC}/Chordophones/Composite Chordophones/Concert Harp", ".", 2.5, (22, 105)),
    "vibes": (f"{VC}/Idiophones/Struck Idiophones/Vibraphone/Hard Mallets", ".", 2.5, (50, 92)),
    "church_organ": (f"{VC}/Aerophones/Edge-blown Aerophones/Pipe Organ/Loud", ".", 3, (24, 100)),
}
NOTE = re.compile(r"_([A-G])(#|b)?(-?\d)(?=[_.])")
PITCH = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def load(path):
    x, sr = sf.read(path, always_2d=True)
    x = x[:, :2] if x.shape[1] > 1 else np.repeat(x, 2, axis=1)
    return x if sr == SR else resample_poly(x, SR, sr, axis=0)


def trim(x, seconds, pre=0.002):
    e = np.convolve(np.abs(x).max(axis=1), np.ones(64) / 64, "same")
    start = max(0, int(np.argmax(e > e.max() * 0.06)) - int(pre * SR))
    x = x[start: start + int(seconds * SR)].copy()
    k = min(len(x), int(0.04 * SR))
    x[-k:] *= np.linspace(1, 0, k)[:, None]
    return x * 0.9 / (np.abs(x).max() + 1e-9)


def true_pitch(x, pitch_class, span):
    """Pick the octave whose harmonics explain the spectrum best, then fine-tune."""
    y = x.mean(axis=1)[int(.04 * SR): int(1.2 * SR)]
    n = 2 ** 18
    mag = np.abs(np.fft.rfft(y * np.hanning(len(y)), n))
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)

    def peak(f):
        a, b = int(f * 2 ** (-.45 / 12) * n / SR), int(f * 2 ** (.45 / 12) * n / SR) + 2
        k = a + int(np.argmax(mag[a:b]))
        return mag[k], k * SR / n

    auto = np.fft.irfft(np.abs(np.fft.rfft(y, 2 * len(y))) ** 2)
    best = None
    for m in range(span[0], span[1] + 1):
        if m % 12 != pitch_class:
            continue
        lag = SR / hz(m)
        w = max(2, int(lag * 0.025))
        fit = auto[int(lag) - w: int(lag) + w + 1].max() / auto[0]
        if best is None or fit > best[0] + 0.06 * (1 if m < best[1] else -1):   # near ties go to the higher octave
            best = (fit, m)
    m = best[1]
    g, f = peak(hz(m))
    h, f2 = peak(hz(m) * 2)
    f = f if g > h * 0.3 else f2 / 2
    return 69 + 12 * np.log2(f / 440), best[0]


def pitched(job):
    name, path, seconds, span, take = job
    m = NOTE.search(path.name)
    if not m:
        return None
    pc = (PITCH[m[1]] + (1 if m[2] == "#" else -1 if m[2] == "b" else 0)) % 12
    midi, fit = true_pitch(trim(load(path), seconds), pc, span)
    return name, m[0], midi, fit, round((midi - pc) / 12) - int(m[3]), pc + 12 * int(m[3]), path, seconds, take


def save(row):
    """`shift` is the octave numbering most of this instrument's recordings agree on."""
    name, midi, path, seconds, take = row
    (OUT / name).mkdir(parents=True, exist_ok=True)
    sf.write(OUT / name / f"{round(midi * 100)}_{take}.flac", trim(load(path), seconds), SR, subtype="PCM_16")


def drum(job):
    name, mics, seconds, take = job
    parts = [(load(f), g) for f, g in mics]
    n = max(len(x) for x, _ in parts)
    out = np.zeros((n, 2))
    for x, g in parts:
        out[: len(x)] += x * g
    (OUT / name).mkdir(parents=True, exist_ok=True)
    sf.write(OUT / name / f"{take}.flac", trim(out, seconds), SR, subtype="PCM_16")


def main(root):
    jobs = []
    for name, (folder, pat, sec, span) in PITCHED.items():
        files = sorted(f for f in (root / folder).glob("*.wav") if re.search(pat, f.name))
        jobs += [(name, f, sec, span, i) for i, f in enumerate(files)]
    hits = []
    d = root / VD

    def group(name, mic, pattern, others, sec, keep):
        files = sorted((d / mic).glob(pattern), key=lambda f: [int(q) for q in re.findall(r"\d+", f.stem)])[-keep:]
        for i, f in enumerate(files):
            mics = [(f, 1.0)]
            for other, g in others:
                tag = f.parts[-3]
                twin = d / other / f.parent.name / f.name.replace(tag, other, 1)
                if twin.exists():
                    mics.append((twin, g))
            hits.append((name, mics, sec, i))

    group("kick", "kickmic/kick", "*", (("oh", .4), ("room", .5)), .6, 4)
    group("snare", "snaremic/snare", "*center*", (("oh", .8), ("room", .7)), .7, 6)
    group("flam", "snaremic/snare", "*flam*", (("oh", .8), ("room", .7)), .8, 3)
    group("hat", "oh/hh", "*closed*", (), .25, 6)
    group("open", "oh/hh", "*open*", (), .8, 4)
    group("crash", "oh/crash", "*", (), 3, 3)
    group("tom", "oh/ltom", "*", (("room", .8),), 1.2, 4)
    for i, f in enumerate(sorted((root / VC / "Idiophones/Struck Idiophones/Claps").glob("Clap_*.wav"))):
        hits.append(("clap", [(f, 1.0)], .5, i))
    for i, f in enumerate(sorted((root / VC / "Membranophones/Struck Membranophones/Timpani 2/Hit").glob("*.wav"))[::6]):
        hits.append(("timpani", [(f, 1.0)], 1.8, i))
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(drum, hits))
        found = {}
        for r in filter(None, pool.map(pitched, jobs)):
            found.setdefault(r[0], []).append(r)
        keep = []
        for name, rows in found.items():
            shifts = [r[4] for r in rows]
            shift = max(set(shifts), key=shifts.count)
            for i, r in enumerate(rows):
                label = r[5] + 12 * shift
                cents = (r[2] - label + 6) % 12 - 6 if r[4] == shift else 0
                rows[i] = r[:2] + (label + cents,) + r[3:]
                keep.append((name, label + cents, r[6], r[7], r[8]))
            print(name, "octave outliers corrected:", sum(q != shift for q in shifts), "of", len(rows))
        list(pool.map(save, keep))
    for name, rows in found.items():
        rows.sort(key=lambda r: r[2])
        print(f"{name:15} {len(rows):3} notes  {rows[0][2]:.1f}-{rows[-1][2]:.1f}  weakest fit {min(r[3] for r in rows):.2f}  "
              + " ".join(f"{r[1][1:]}={r[2]:.1f}" for r in rows[:: max(1, len(rows) // 5)]))
    print({n: sum(1 for h in hits if h[0] == n) for n in dict.fromkeys(h[0] for h in hits)})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
