import os
import numpy as np
import pytest
from ragebeats import instruments as ins, learn, sounds
from ragebeats.dsp import SR, midi_hz
from ragebeats.loop import SCALE
from ragebeats.mixdown import pick_presets, render
from ragebeats.recipes import SLAYR
from ragebeats.songs import clips, compose

needs_synth = pytest.mark.skipif("SURGE_VST3" not in os.environ, reason="Surge XT is not set up")


def params(seed=0, **more):
    return {**learn.random_params(SLAYR, np.random.default_rng(seed)), **more}


@pytest.mark.parametrize("seed", range(40))
def test_the_loop_is_simple_and_locked_to_the_grid(seed):
    b = compose(params(seed), seed)
    lp = b.loop
    for name, notes in clips(lp).items():
        assert notes and all(float(s).is_integer() and 0 <= s < 64 for s, _, _ in notes)            # nothing off the beat
        assert all((m - lp.root) % 12 in SCALE and 28 <= m <= 110 for _, _, m in notes)
    assert 6 <= len(lp.lead) <= 20                                                                  # singable
    assert [x for x in lp.lead if x[0] < 15] == [(s - 32, ln, m) for s, ln, m in lp.lead if 32 <= s < 47]
    for name, line in lp.bass.items():
        assert all(28 <= m <= 53 for _, _, m, _ in line)
        for half in (0, 32):                                                                        # the 808 shuts up every two bars
            assert max(s + ln for s, ln, _, _ in line if half <= s < half + 32) <= half + 28


@pytest.mark.parametrize("seed", range(20))
def test_the_song_builds_to_one_climax(seed):
    b = compose(params(seed), seed)
    names = [s["name"] for s in b.sections]
    top = names.index("climax")
    assert names[top - 1] == "build" and names[top - 2] == "breakdown"
    assert b.sections[top]["gain"] == max(s["gain"] for s in b.sections)
    assert len(b.sections[top]["parts"]) == max(len(s["parts"]) for s in b.sections)
    assert .3 <= sum(s["bars"] for s in b.sections if not s["bass"]) / (b.steps / 16) <= .6          # plenty of time without bass
    keys = [s["key"] for s in b.sections]
    assert sum(x != y for x, y in zip(keys, keys[1:])) <= 1
    assert 70 <= b.steps * 60 / b.bpm / 4 <= 125


def test_neighbouring_beats_do_not_share_presets():
    rng, used = np.random.default_rng(0), []
    for seed in range(8):
        new = list(pick_presets(compose(params(seed), seed), used, rng).values())
        assert not set(new) & set(used[-12:]) and len(set(new)) == len(new)
        used += new
    assert all(len(sounds.candidates(r)) >= 20 for r in sounds.ROLES)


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
def test_render_is_clean_and_the_climax_is_loudest():
    p = params(3)
    b = compose(p, 7)
    p["presets"] = pick_presets(b, [], np.random.default_rng(3))
    x, _ = render(b, p, 7)
    assert np.isfinite(x).all() and .5 < np.abs(x).max() <= 1 and abs(x.mean()) < .01
    loud, a = {}, 0
    for s in b.sections:
        n = int(s["bars"] * 16 * 60 / b.bpm / 4 * SR)
        loud[s["name"]] = np.sqrt(np.mean(x[a: a + n] ** 2))
        a += n
    assert loud["climax"] > loud["drop"] > loud["breakdown"] and loud["climax"] > 1.8 * loud["breakdown"]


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
