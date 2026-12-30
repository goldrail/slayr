"""Picks settings for new beats and moves toward the ones that score well."""
import json
import numpy as np


ENGINE = 11                                         # raise this when settings change meaning


def random_params(recipe, rng):
    p = {k: float(rng.uniform(lo, hi)) for k, (lo, hi) in recipe["ranges"].items()}
    p.update({k: v[int(rng.integers(len(v)))] for k, v in recipe["choices"].items()})
    p["bpm"] = round(p["bpm"])
    return p


def next_params(recipe, history, rng, explore=0.2):
    """history = [(params, score 0-10)]. No useful scores yet means random."""
    good = [(p, s) for p, s in history if s >= 3]
    if not good or rng.random() < explore:
        return random_params(recipe, rng)
    scores = np.array([s for _, s in good], float)
    w = np.exp((scores - scores.max()) / 1.2)
    pick = lambda: good[int(rng.choice(len(good), p=w / w.sum()))][0]
    a, b = pick(), pick()
    step = 0.30 - 0.022 * scores.max()                # better scores, smaller changes
    child = {}
    for k, (lo, hi) in recipe["ranges"].items():
        base = (a if rng.random() < 0.5 else b).get(k, (lo + hi) / 2)
        child[k] = float(np.clip(base + rng.normal(0, step) * (hi - lo), lo, hi))
    for k, opts in recipe["choices"].items():
        child[k] = opts[int(rng.integers(len(opts)))] if rng.random() < step else (a if rng.random() < .5 else b).get(k, opts[0])
    child["bpm"] = round(child["bpm"])
    return child


def load(path):
    return json.loads(path.read_text()) if path.exists() else {"beats": {}}


def save(path, data):
    path.write_text(json.dumps(data, indent=1))


def history(data, artist):
    """Only beats from the current way of writing count: old settings mean something else now."""
    return [(b["params"], b["score"]) for b in data["beats"].values()
            if b["artist"] == artist and b.get("score") is not None and b.get("engine") == ENGINE]
