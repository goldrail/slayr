"""Sampling. Writes an original soundtrack-style passage, 'records' it slower and lower,
then speeds it up and chops it the way a producer would flip a game soundtrack."""
import numpy as np
from .dsp import SR, add, bitcrush, butter_filter, distort, reverb, to_stereo
from .voices import VOICES

ENSEMBLES = {                                       # tune, accompaniment, bed
    "battle": ("brass", "pizzicato", "strings"),
    "town": ("flute", "harp", "strings"),
    "save_room": ("piano", "music_box", "choir"),
    "final_boss": ("choir", "church_organ", "tremolo"),
    "sky_level": ("violin", "piano", "choir"),
}


def record(chords, tune, bpm, up, ensemble, rng, p):
    """Four bars, performed `up` semitones low and proportionally slow, then resampled up."""
    ratio = 2 ** (up / 12)
    step = 60 / bpm / 4 * ratio
    n = int(64 * step * SR)
    buf = np.zeros((n, 2))
    lead_v, comp_v, bed_v = (VOICES[v] for v in ENSEMBLES[ensemble])

    def play(fn, m, s, ln, gain):
        x = fn(m - up, ln * step, rng, p)
        x = x if x.ndim == 2 else to_stereo(x)
        add(buf, x / (np.sqrt(np.mean(x ** 2)) + 1e-9), int(s * step * SR), gain)

    for b, notes in enumerate(chords):
        for m in notes:
            play(bed_v, m, b * 16, 15.5, 0.05)
        order = [0, 1, 2, 3, 2, 1, 2, 3]
        for k in range(8):                          # rolling arpeggio, a soundtrack staple
            play(comp_v, notes[order[k]] + (12 if k > 3 else 0), b * 16 + k * 2, 2, 0.07)
    for s, ln, m in tune:
        play(lead_v, m + 12, s, ln, 0.13)
    buf = reverb(buf, rng, 1.8, 0.3)
    pos = np.arange(int(n / ratio)) * ratio
    out = np.column_stack([np.interp(pos, np.arange(n), buf[:, c]) for c in (0, 1)])
    # sounds lifted off an old disc: narrow band, a little grit
    out = butter_filter(butter_filter(out, "highpass", 180), "lowpass", 9500, 1)
    out = distort(out, 9)
    return out * 0.85 + bitcrush(out, 9, 2) * 0.15


PATTERNS = [                                        # which 8th-note slice plays when
    [0, 1, 0, 1, 4, 5, 4, 4],
    [0, 0, 2, 3, 0, 0, 6, 7],
    [0, 1, 2, 2, 4, -5, 6, 6],
    [4, 4, 0, 1, 4, 4, -3, 2],
    [0, 3, 0, 3, 5, 5, 6, -7],
]


def flip_bar(sample, b, step, pattern):
    """One bar of the loop with its slices rearranged. Negative numbers play a slice backwards."""
    w = int(2 * step * SR)
    out = np.zeros((int(16 * step * SR) + w, 2))
    fade = np.minimum(1, np.minimum(np.arange(w), np.arange(w)[::-1]) / (0.004 * SR))[:, None]
    for k, s in enumerate(PATTERNS[(pattern + b // 2) % len(PATTERNS)]):
        a = int((b * 16 + abs(s) * 2) * step * SR)
        piece = sample[a: a + w]
        if len(piece) < w:
            piece = np.vstack([piece, np.zeros((w - len(piece), 2))])
        at = int(k * 2 * step * SR)
        out[at: at + w] += (piece[::-1] if s < 0 else piece) * fade
    return out
