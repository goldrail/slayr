import os
import numpy as np
import pytest
from ragebeats import instruments as ins, learn, sounds
from ragebeats.dsp import SR, midi_hz
from ragebeats.mixdown import TONE, balance, build_drums, pick_presets, render
from ragebeats.recipes import SLAYR
from ragebeats.songs import clips, compose

needs_synth = pytest.mark.skipif("SURGE_VST3" not in os.environ, reason="Surge XT is not set up")


def params(seed=0, **more):
    return {**learn.random_params(SLAYR, np.random.default_rng(seed)), **more}


@pytest.mark.parametrize("seed", range(40))
def test_the_loops_are_in_key_and_locked_to_the_grid(seed):
    b = compose(params(seed), seed)
    for lp in b.loops.values():
        for late in (False, True):
            for name, notes in clips(lp, late).items():
                assert notes and all(float(s).is_integer() and 0 <= s < 64 for s, _, _ in notes), name
                assert all((m - lp.root) % 12 in lp.scale and 21 <= m <= 112 for _, _, m in notes), name
        first, again = ([(s % 32, m) for s, _, m in lp.lead if s // 32 == k] for k in (0, 1))
        assert first == again and 7 <= len(first) <= 18                         # one hook, repeated so you remember it
        assert [x[::2] for x in lp.lead if x[0] < 56] == [x[::2] for x in lp.lead2 if x[0] < 56]
        for line in lp.bass.values():
            assert line and all(28 <= m <= 53 for _, _, m, _ in line)
        for half in (0, 32):                                                    # the 808 shuts up every two bars
            assert max(s + ln for s, ln, _, _ in lp.bass["main"] if half <= s < half + 32) <= half + 28
        assert all(0 <= s < 64 for d in lp.drums.values() for s, _, _ in d)
    assert b.loops["A"].lead != b.loops["B"].lead and b.loops["A"].chords != b.loops["B"].chords
    assert b.loops["A"].lead != b.loops["A"].lead2


@pytest.mark.parametrize("concept", SLAYR["choices"]["concept"])
@pytest.mark.parametrize("seed", range(4))
def test_the_song_keeps_changing_and_builds_to_one_climax(concept, seed):
    b = compose(params(seed, concept=concept), seed)
    names = [s["name"] for s in b.sections]
    build = names.index("build")
    top = min(names.index("climax"), names.index("climax 2"))
    assert names[build - 1] == "breakdown" and top - build <= 2 and b.sections[build]["bars"] == 8
    most = max(len(h) for s in b.sections for h in s["halves"])
    assert most == max(len(h) for s in b.sections if s["name"].startswith("climax") for h in s["halves"]) >= 7
    assert len(b.parts) >= 9
    feel = [(s["loop"], tuple(s["halves"][0]), tuple(s["drums"]), s["bass"]) for s in b.sections]
    assert all(x != y for x, y in zip(feel, feel[1:]))                          # no section repeats the one before it
    assert len({d for s in b.sections for d in s["drums"] if d}) >= 5
    keys = [s["key"] for s in b.sections]
    assert sum(x != y for x, y in zip(keys, keys[1:])) <= 1
    assert 95 <= b.steps * 60 / b.bpm / 4 <= 135


def test_the_roll_speeds_up():
    snares = [s for s, k, _ in build_drums(8) if k == "snare"]
    gaps = np.diff(snares)
    assert gaps[0] == 4 and gaps[-1] == .5 and all(np.diff(gaps) <= 0) and max(snares) < 124


def test_neighbouring_beats_do_not_share_presets():
    rng, used = np.random.default_rng(0), []
    for seed in range(5):
        new = list(pick_presets(compose(params(seed), seed), used, rng).values())
        assert not set(new) & set(used[-10:]) and len(set(new)) == len(new)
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
    assert np.abs(balance(x) - TONE).max() < 2.5                               # as dark and bass-led as the real thing
    loud, a = {}, 0
    for s in b.sections:
        n = int(s["bars"] * 16 * 60 / b.bpm / 4 * SR)
        loud[s["name"]] = np.sqrt(np.mean(x[a: a + n] ** 2))
        a += n
    assert loud["climax"] > loud["drop"] > loud["breakdown"] and loud["climax"] > 1.25 * loud["breakdown"]           # real ones only drop about 3 to 5 dB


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


@pytest.mark.parametrize("seed", range(5))
def test_the_tune_is_there_from_the_first_second(seed):
    for concept in SLAYR["choices"]["concept"]:
        b = compose(params(seed, concept=concept, hook="run"), seed)
        first = b.sections[0]
        assert set(first["halves"][0]) & {"tune", "bells"} and not first.get("opens")
        assert min(s for s, _, _ in b.loops["A"].lead) <= 2
        assert len([x for x in b.loops["A"].lead if x[0] < 32]) >= 12                # a running hook really runs


@pytest.mark.parametrize("seed", range(6))
def test_the_melodic_style_writes_a_new_tune_in_key(seed):
    from ragebeats.recipes import MELODIC
    p = learn.random_params(MELODIC, np.random.default_rng(seed))
    b, other = compose(p, seed), compose(p, seed + 100)
    lp = b.loops["A"]
    assert 148 <= b.bpm <= 152 and lp.lead != other.loops["A"].lead
    for name in b.parts:
        notes = clips(lp)[name]
        assert notes and all(0 <= s < 64 and (m - lp.root) % 12 in lp.scale and 21 <= m <= 112 for s, _, m in notes), name
    assert all(28 <= m <= 53 for line in lp.bass.values() for _, _, m, _ in line)
    assert {d for s in b.sections for d in s["drums"] if d} <= set(lp.drums)
    assert max(x[2] for x in lp.lead) - min(x[2] for x in lp.lead) >= 9


def test_the_808_plays_in_tune_and_is_loud_enough_above_the_sub():
    from ragebeats import instruments as ins
    from ragebeats.dsp import SR, midi_hz
    p = {"bass_drive": 12, "bass_top": 750, "bass_tail": .6}
    y = ins.bass808([(0, 1.0, 36, None)], 1.2, p)
    assert np.isfinite(y).all() and np.abs(y).max() <= 1
    late = y[int(.2 * SR): int(.9 * SR)]
    spec, hz = np.abs(np.fft.rfft(late * np.hanning(len(late)))) ** 2, np.fft.rfftfreq(len(late), 1 / SR)
    assert abs(hz[spec.argmax()] - midi_hz(36)) < 2
    ratio = 10 * np.log10(spec[hz > 100].sum() / spec[hz <= 100].sum())
    assert ratio > -9                                    # overtones a laptop can play


@pytest.mark.parametrize("k", range(4))
def test_melodic_808_patterns_leave_the_clap_alone(k):
    from ragebeats.recipes import MELODIC
    p = {**learn.random_params(MELODIC, np.random.default_rng(k)), "pattern": k}
    lp = compose(p, k).loops["A"]
    for name in ("main", "jump", "verse"):
        starts = [s % 16 for s, *_ in lp.bass[name]]
        assert 8 not in starts
        ends = sorted((s, s + ln) for s, ln, *_ in lp.bass[name])
        assert all(a[1] <= b[0] + 1e-6 for a, b in zip(ends, ends[1:])), "808 notes overlap"
    assert len(lp.bass["verse"]) < len(lp.bass["main"])


def test_the_verse_has_room_for_a_voice_and_can_be_explained():
    from ragebeats.explain import explain
    from ragebeats.recipes import MELODIC
    p = learn.random_params(MELODIC, np.random.default_rng(3))
    b = compose(p, 3)
    verses = [s for s in b.sections if s.get("rap")]
    assert sum(s["bars"] for s in verses) == 16
    assert all("pops" not in h and "xylo" not in h for s in verses for h in s["halves"])
    text = explain("Test", {"artist": "slayr-melodic", "params": p, "seed": 3}, MELODIC)
    assert "verse" in text and "808" in text and "Melody it kept" in text


@pytest.mark.parametrize("kind", ["pulse", "metal", "bounce", "three", "sing"])
def test_blueprints_are_playable_and_get_going_fast(kind):
    from ragebeats.recipes import recipe_for
    for seed in range(12):
        p = {**learn.random_params(recipe_for("slayr-songs", kind), np.random.default_rng(seed)), "concept": kind}
        b = compose(p, seed)
        start = 0
        for sec in b.sections:
            lp = b.loops[sec["loop"]]
            for name in {x for h in sec["halves"] for x in h}:
                assert lp.custom[name] and all(0 <= s < 64 and ln > 0 and 28 <= m <= 110 for s, ln, m in lp.custom[name]), name
            assert all(d is None or d in lp.drums for d in sec["drums"])
            assert sec["bass"] is None or sec["bass"] in lp.bass
        for sec in b.sections:                            # the 808 arrives within 14 seconds, like the real songs
            if sec["bass"]:
                break
            start += sec["bars"] * 240 / b.bpm
        assert start < 14
        assert sum(s["bars"] for s in b.sections if s.get("rap")) >= 16
        for lp in b.loops.values():
            for line in lp.bass.values():
                spans = sorted((s, s + ln) for s, ln, *_ in line)
                assert all(x[1] <= y[0] + .01 for x, y in zip(spans, spans[1:]))


def test_blueprints_share_nothing():
    from ragebeats.recipes import SONGS, recipe_for
    beats = []
    for kind in SONGS["concepts"]:
        p = {**learn.random_params(recipe_for("slayr-songs", kind), np.random.default_rng(1)), "concept": kind}
        beats.append(compose(p, 1))
    layouts = [tuple((s["bars"], bool(s["bass"])) for s in b.sections) for b in beats]
    sounds = [frozenset(x["role"] for x in b.parts.values()) for b in beats]
    drums = [tuple(sorted(next(iter(b.loops.values())).drums.items(), key=str)[0][1]) for b in beats]
    assert len(set(layouts)) == len(set(sounds)) == len(set(map(str, drums))) == len(beats)
    for i, a in enumerate(sounds):
        for c in sounds[i + 1:]:
            assert len(a & c) <= len(a | c) * .45


@pytest.mark.parametrize("kind", ["wreck", "solo", "sprint", "haunt", "crash"])
def test_dirty_beats_have_a_hook_from_the_start_a_verse_and_a_climax(kind):
    from ragebeats.recipes import recipe_for
    for seed in range(12):
        p = {**learn.random_params(recipe_for("slayr", kind), np.random.default_rng(seed)), "concept": kind}
        b = compose(p, seed)
        lp = b.loops["A"]
        tune = {(s, m % 12) for s, _, m in lp.custom["hook"]}
        first = {(s, m % 12) for name in b.sections[0]["halves"][0] for s, _, m in lp.custom[name]}
        assert tune <= first                                                # the melody plays from the first second
        for name in {x for sec in b.sections for h in sec["halves"] for x in h}:
            assert lp.custom[name] and all(0 <= s < 64 and ln > 0 and 28 <= m <= 110 for s, ln, m in lp.custom[name]), name
        assert all(d is None or d in lp.drums for sec in b.sections for d in sec["drums"])
        for line in lp.bass.values():
            spans = sorted((s, s + ln) for s, ln, *_ in line)
            assert all(x[1] <= y[0] + .01 for x, y in zip(spans, spans[1:]))
        verse = [sec for sec in b.sections if sec.get("rap")]
        assert sum(sec["bars"] for sec in verse) >= 8 and not any("hook" in h for sec in verse for h in sec["halves"] if kind != "haunt")
        most = max(len(sec["halves"][1]) for sec in b.sections)
        assert len(b.sections[-2]["halves"][1]) >= most - 1 or len(b.sections[-3]["halves"][1]) == most
        others = [v["level"] for k, v in b.parts.items() if k != "hook"]
        assert b.parts["hook"]["level"] > max(others)


def test_dirty_beats_have_their_own_layouts():
    from ragebeats.dirty import DIRTY
    from ragebeats.recipes import recipe_for
    layouts = set()
    for kind in DIRTY:
        p = {**learn.random_params(recipe_for("slayr", kind), np.random.default_rng(1)), "concept": kind}
        layouts.add(tuple((s["bars"], bool(s["bass"]), len(s["halves"][1])) for s in compose(p, 1).sections))
    assert len(layouts) == len(DIRTY)


@pytest.mark.parametrize("kind", ["wreck", "solo", "sprint", "haunt", "crash"])
def test_drops_leave_room_for_the_808(kind):
    from ragebeats.recipes import recipe_for
    p = {**learn.random_params(recipe_for("slayr", kind), np.random.default_rng(2)), "concept": kind}
    assert p["room"] <= .6 and p["bass_tail"] > 2                            # synths step back, the 808 holds
    for sec in compose(p, 2).sections:
        if sec["bass"] and sec.get("hit") and not sec.get("rap"):
            assert not {"power", "slab", "chug", "pulse"} & {x for h in sec["halves"] for x in h}, sec["name"]
        assert sec.get("hush", 0) <= 4
