import os
import numpy as np
import pytest
from ragebeats import instruments as ins, learn, sounds
from ragebeats.dsp import SR, midi_hz
from ragebeats.mixdown import pick_presets, render
from ragebeats.recipes import SLAYR
from ragebeats.melody import MODES
from ragebeats.songs import SCENES, compose, distance, plan_journey, shapeless

needs_synth = pytest.mark.skipif("SURGE_VST3" not in os.environ, reason="Surge XT is not set up")


def params(seed=0, plan=None):
    rng = np.random.default_rng(seed)
    p = learn.random_params(SLAYR, rng)
    p["finish"] = SLAYR["choices"]["finish"][seed % 4]
    p["plan"] = plan or plan_journey(rng, (), SLAYR["taste"], 600)
    return p


@pytest.mark.parametrize("seed", range(20))
def test_beat_rules(seed):
    p = params(seed)
    b = compose(p, seed)
    assert not shapeless(p["plan"])
    keys = [s["key"] for s in b.scenes]
    assert sum(x != y for x, y in zip(keys, keys[1:])) <= 1                     # one key change at most
    assert 65 <= b.steps * 60 / b.bpm / 4 <= 125
    allowed = {x for m in (MODES[p["mode"]],) for x in m}
    for s in b.scenes:
        size = s["bars"] * 16
        assert all(0 <= x[0] < size for x in s["bass"] + s["drums"])
        assert all(26 <= m <= 52 and ln > 0 for _, ln, m, _ in s["bass"])
        for name, notes in s["notes"].items():
            assert all(0 <= t < size and ln > 0 and 24 <= m <= 108 for t, ln, m in notes)
            if name not in ("chug", "growl"):                                   # those two use a clashing half step on purpose
                assert all((m - b.idea.root) % 12 in allowed for _, _, m in notes)


@pytest.mark.parametrize("kind", SCENES)
def test_scenes_have_something_in_them_and_change_when_they_return(kind):
    p = params(4, [(kind, 4), ("bare" if kind != "bare" else "rage", 4), (kind, 4)])
    a, _, c = compose(p, 4).scenes
    assert a["notes"] or a["bass"]
    assert (a["notes"], a["bass"], a["drums"]) != (c["notes"], c["bass"], c["drums"])


def test_new_beats_are_unlike_earlier_ones():
    rng, made = np.random.default_rng(0), []
    for _ in range(6):
        plan = plan_journey(rng, made, SLAYR["taste"], 2500)
        assert all(distance(plan, x) > .6 for x in made)
        made.append(plan)
    tunes = [tuple(compose(params(s), s).idea.hook) for s in range(8)]
    assert len(set(tunes)) == 8


def test_beats_never_share_a_preset():
    rng, used = np.random.default_rng(0), []
    for seed in range(8):
        new = list(pick_presets(compose(params(seed), seed), used, rng).values())
        assert not set(new) & set(used) and len(set(new)) == len(new)
        used += new
    assert all(len(sounds.candidates(r)) >= 40 for r in sounds.ROLES)


def strength(x, hz):
    x = x if x.ndim == 1 else x.mean(1)
    f = np.fft.rfftfreq(len(x) * 4, 1 / SR)
    mag = np.abs(np.fft.rfft(x * np.hanning(len(x)), len(x) * 4))
    near = lambda h: mag[np.abs(f - h) < h * 0.012].max()
    return near(hz) / max(near(hz * 2 ** (1 / 12)), near(hz * 2 ** (-1 / 12)))


def test_808_is_in_tune():
    b = ins.bass808([(0, 1.2, 33, None)], 1.5, params())
    assert strength(b[int(.15 * SR):int(1.0 * SR)], midi_hz(33)) > 2


@needs_synth
def test_synth_is_in_tune():
    from ragebeats import surge
    x = surge.play("Leads/Acidofil", [(0, 1.0, 57, 110)], 1.2)
    assert strength(x, 220) > 1.6


@needs_synth
@pytest.mark.parametrize("part", range(4))
def test_render_is_clean(part):
    p = params(part, [(k, 2) for k in list(SCENES)[part::4]])                      # every scene gets rendered once
    b = compose(p, 7)
    p["presets"] = pick_presets(b, [], np.random.default_rng(3))
    x, _ = render(b, p, 7)
    assert np.isfinite(x).all() and .5 < np.abs(x).max() <= 1 and abs(x.mean()) < .01


def test_learning_moves_toward_high_scores():
    good, bad = params(1), params(2)
    kids = [learn.next_params(SLAYR, [(good, 9), (bad, 3)], np.random.default_rng(i), explore=0) for i in range(60)]
    dist = lambda x, y: sum(abs(x[k] - y[k]) / (hi - lo) for k, (lo, hi) in SLAYR["ranges"].items())
    assert np.mean([dist(k, good) for k in kids]) < 0.5 * np.mean([dist(k, bad) for k in kids])


def test_the_picker_drops_the_lookalike():
    from ragebeats.listen import most_different
    a, b = np.zeros(4), np.ones(4)
    assert sorted(most_different([a, a + .01, b], 2)) in ([0, 2], [1, 2])
    assert most_different([a, b], 1, heard=[a]) == [1]
