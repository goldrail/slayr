"""Compares finished audio, so beats that came out sounding alike can be thrown away."""
import numpy as np
from scipy.signal import stft
from .dsp import SR


def soundprint(x):
    """Tone, how much each band moves, how punchy it is, and how loud and quiet parts unfold over time."""
    f, _, z = stft(x.mean(axis=1), SR, nperseg=4096)
    power = np.abs(z) ** 2
    edges = np.geomspace(150, 12000, 25)
    bands = np.log10(np.array([power[(f >= a) & (f < b)].sum(axis=0) for a, b in zip(edges, edges[1:])]) + 1e-6)
    hits = np.maximum(np.diff(bands, axis=1), 0).mean(axis=1) * 3
    bands = bands[:, bands.max(axis=0) > -3]
    shape = bands - bands.mean(axis=0)
    arc = np.array([c.std() for c in np.array_split(x.mean(axis=1), 24)])
    return np.concatenate([shape.mean(axis=1), shape.std(axis=1), hits, arc / arc.max() * .5])


def most_different(prints, keep, heard=()):
    """Greedy pick: each new choice is the one furthest from everything already chosen or already heard."""
    gap = lambda i, others: min((float(np.linalg.norm(prints[i] - o)) for o in others), default=0.0)
    chosen = []
    while len(chosen) < keep:
        left = [i for i in range(len(prints)) if i not in chosen]
        chosen.append(max(left, key=lambda i: gap(i, [*heard, *(prints[c] for c in chosen)])))
    return chosen
