import os
import numpy as np
import pytest
from ragebeats import instruments as ins, learn, sounds
from ragebeats.dsp import SR, midi_hz
from ragebeats.mixdown import pick_presets, render
from ragebeats.recipes import SLAYR
from ragebeats.songs import LANES, MINOR

needs_synth = pytest.mark.skipif("SURGE_VST3" not in os.environ, reason="Surge XT is not set up")


def params(seed=0, lane="rage"):
    return dict(learn.random_params(SLAYR, np.random.default_rng(seed)), lane=lane)


def beat(lane, seed):
    return LANES[lane](params(seed, lane), np.random.default_rng(seed))


@pytest.mark.parametrize("lane", LANES)
@pytest.mark.parametrize("seed", range(12))
def test_song_rules(lane, seed):
    b = beat(lane, seed)
    keys = [x.get("key", 0) for x in b.playlist]
    assert sum(a != c for a, c in zip(keys, keys[1:])) <= 1                     # one key change at most
    assert 80 <= len(b.playlist) * 64 * 60 / b.bpm / 4 <= 125
    flags = {"open_up", "close", "hit", "hush", "stutter", "tape", "scream", "triplet", "key", "bass", "drums"}
    for block in b.playlist:
        assert block.get("bass", "main") in b.bass and block.get("drums", "main") in b.drums
        assert all(v in b.parts[k]["clips"] for k, v in block.items() if k not in flags)
    for name, line in b.bass.items():                                           # only the switch-up jumps an octave
        assert all(24 <= m <= (53 if name == "switch" else 41) and 0 <= s and s + ln <= 64.01 for s, ln, m, _ in line)
    for bar in (1, 3):                                                          # the pause before the next bar
        assert max(s + ln for s, ln, _, _ in b.bass["main"] if s // 16 == bar) <= bar * 16 + 12.01
    layers = [len(set(x) - flags) for x in b.playlist]
    assert max(layers) >= 5 and len({tuple(sorted(x)) for x in b.playlist}) >= 9


@pytest.mark.parametrize("seed", range(12))
def test_wrong_notes_only_where_they_are_meant(seed):
    out = lambda b: {(m - b.root) % 12 for p in b.parts.values() for c in p["clips"].values() for _, _, m in c} - set(MINOR)
    assert out(beat("melodic", seed)) == set()
    assert out(beat("rage", seed)) <= {1}                                       # the flat second
    assert out(beat("abstract", seed)) <= {1, 6}


def test_beats_never_share_a_preset():
    rng, used = np.random.default_rng(0), []
    for lane in list(LANES) * 3:
        new = list(pick_presets(beat(lane, 1), used, rng).values())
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
@pytest.mark.parametrize("lane", LANES)
def test_render_is_clean(lane):
    p, b = params(3, lane), beat(lane, 3)
    b.playlist = [b.playlist[1], b.playlist[5], b.playlist[-1]]
    p["presets"] = pick_presets(b, [], np.random.default_rng(3))
    x, _ = render(b, p, 7)
    assert np.isfinite(x).all() and .5 < np.abs(x).max() <= 1 and abs(x.mean()) < .01


def test_learning_moves_toward_high_scores():
    good, bad = params(1), params(2)
    kids = [learn.next_params(SLAYR, [(good, 9), (bad, 3)], np.random.default_rng(i), explore=0) for i in range(60)]
    dist = lambda x, y: sum(abs(x[k] - y[k]) / (hi - lo) for k, (lo, hi) in SLAYR["ranges"].items())
    assert np.mean([dist(k, good) for k in kids]) < 0.5 * np.mean([dist(k, bad) for k in kids])
