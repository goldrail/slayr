import numpy as np
import pytest
from ragebeats import instruments as ins, learn
from ragebeats.compose import FORMS, compose
from ragebeats.dsp import SR, midi_hz
from ragebeats.recipes import SLAYR
from ragebeats.render import render
from ragebeats.sampler import record
from ragebeats.voices import VOICES


def params(seed=0):
    return learn.random_params(SLAYR, np.random.default_rng(seed))


def world_at(song, step):
    return next(song.worlds[w] for _, w, first, bars in song.sections if step < (first + bars) * 16)


@pytest.mark.parametrize("seed", range(40))
def test_every_layer_follows_the_key_of_its_section(seed):
    p = params(seed)
    s = compose(p, SLAYR, np.random.default_rng(seed))
    ok = lambda step, m: (m - world_at(s, step).root) % 12 in SLAYR["scale"]
    assert all(ok(st, m) for bus, _, st, _, c in s.notes if bus != "perc" for m in c)
    assert all(ok(st, m) for st, _, m in s.glide)
    assert all(ok(st, m) and 24 <= m <= 50 for st, _, m, _ in s.bass)
    assert all(0 <= x[0] < s.bars * 16 + 1 for x in s.bass + s.hits)


@pytest.mark.parametrize("form", FORMS)
def test_songs_change_key_switch_up_and_stack_layers(form):
    p = dict(params(1), form=form)
    s = compose(p, SLAYR, np.random.default_rng(1))
    roots = [s.worlds[w].root % 12 for w in "ABC"]
    assert len(set(roots)) >= 2 and roots[2] != roots[0]
    final = [x for x in s.sections if x[0] == "drop"][-1]
    a, b = (final[2] + final[3] - 1) * 16, (final[2] + final[3]) * 16
    assert len({n[0] for n in s.notes if a <= n[2] < b}) >= 12


def strength(x, hz):
    x = x if x.ndim == 1 else x.mean(1)
    f = np.fft.rfftfreq(len(x) * 4, 1 / SR)
    mag = np.abs(np.fft.rfft(x * np.hanning(len(x)), len(x) * 4))
    near = lambda h: mag[np.abs(f - h) < h * 0.012].max()
    return near(hz) / max(near(hz * 2 ** (1 / 12)), near(hz * 2 ** (-1 / 12)))


@pytest.mark.parametrize("name", sorted(set(VOICES) - {"siren", "orchestra_hit", "taiko"}))
def test_instruments_are_in_tune(name):
    x = VOICES[name](57, 1.0, np.random.default_rng(0), params())
    assert strength(x[int(.2 * SR):] if name == "hoover" else x, 220) > 1.6


def test_sped_up_sample_lands_in_key():
    p = dict(params(), ensemble="town", bpm=150)
    x = record([[57, 57, 57, 57]] * 4, [], 150, 5, "town", np.random.default_rng(0), p)
    assert abs(len(x) / SR - 64 * 60 / 150 / 4) < 0.01
    assert strength(x, 220) > 1.6


def test_808_and_lead_are_in_tune():
    p = params()
    b = ins.bass808([(0, 1.2, 33, None)], 1.5, p)
    assert strength(b[int(.15 * SR):int(1.0 * SR)], midi_hz(33)) > 2
    l = ins.lead([(0, 1.2, 69)], 1.5, np.random.default_rng(0), p)
    assert strength(l[int(.2 * SR):int(1.1 * SR)], 440) > 2


def test_render_is_clean_and_repeatable(monkeypatch):
    short = [("intro", "A", 1), ("build", "A", 2), ("drop", "A", 2), ("dnb", "B", 1), ("dubstep", "B", 1), ("metal", "C", 1),
             ("edm", "C", 1), ("breakdown", "C", 1), ("outro", "C", 2)]
    monkeypatch.setitem(FORMS, "short", short)            # every kind of section, kept brief
    p = dict(params(3), form="short")
    a, song, _ = render(p, SLAYR, 7)
    b, _, _ = render(p, SLAYR, 7)
    assert np.array_equal(a, b)
    assert np.isfinite(a).all() and np.abs(a).max() <= 1
    assert abs(a.mean()) < 0.01


def test_learning_moves_toward_high_scores():
    good, bad = params(1), params(2)
    kids = [learn.next_params(SLAYR, [(good, 9), (bad, 3)], np.random.default_rng(i), explore=0) for i in range(60)]
    dist = lambda x, y: sum(abs(x[k] - y[k]) / (hi - lo) for k, (lo, hi) in SLAYR["ranges"].items())
    assert np.mean([dist(k, good) for k in kids]) < 0.5 * np.mean([dist(k, bad) for k in kids])
