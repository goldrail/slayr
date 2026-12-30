"""The knobs for each artist. Ranges are searched by the learner, choices are picked per beat.

SLAYR comes from watching Slayr and waera build beats on screen, plus the measured tempos of the songs.
156 to 172 BPM. Slayr's own songs mostly sit between 140 and 157, and feel fast because the melody never stops moving.
"""
SLAYR = {
    "ranges": {
        "bpm": (156, 172), "tune": (-60, 40), "chord_drive": (2, 6), "lead_drive": (2, 6),
        "bass_drive": (6, 14), "bass_top": (600, 1400), "bass_tail": (.5, .9), "bass_level": (.85, 1.15),
        "synth_level": (.9, 1.15), "drum_level": (.9, 1.1), "drum_drive": (4, 10), "drum_pitch": (-2, 2), "hat_pitch": (-2, 4),
        "snare_zap": (150, 700), "snare_ring": (240, 700), "ring": (0, .05), "crush": (0, .25), "pump": (.45, .75),
        "space": (.03, .08), "loudness": (-9, -8), "live": (.2, .7),
    },
    "choices": {
        "root": [-3, -2, -1, 0, 1, 2, 3], "concept": ["guitar", "waera", "texture", "piano", "stab"], "hook": ["run", "run", "bounce"], "mode": ["minor", "dark"], "drive": [True, True, False], "bounce": [True, False],
        "open_at": [0, 10, 14],
    },
}
# The warm side, after "Love Blur": cleaner drums, a rounder 808, tempo right around 150.
MELODIC = {
    "ranges": {**SLAYR["ranges"], "bpm": (148, 152), "tune": (-30, 10), "bass_drive": (9, 15), "bass_top": (500, 1000), "drum_drive": (3, 6),
               "drum_pitch": (-1, 1), "crush": (0, .04), "pump": (.2, .4), "space": (.08, .16), "live": (.4, .8), "bass_level": (1.5, 1.9), "bass_tail": (.45, .8)},
    "choices": {"root": [-3, -2, -1, 0, 1, 2, 3], "concept": ["melodic"], "bounce": [True], "open_at": [14], "form": ["long", "short"], "pattern": [0, 1, 2, 3],
                "tone": [(-2.0, -5.8, -11.5, -14.0, -17.5, -17.5)]},                    # less sub and more punch than the real drop, so it still hits on a laptop
}
# Five song blueprints (blueprints.py). Each has its own tempo, 808, drums and tone, and learns only from its own scores.
# `tone` starts from the real song and keeps a little more punch above the sub, so it still hits on a laptop.
SHARED = {**SLAYR["ranges"], "crush": (0, .1), "loudness": (-9, -8)}


def _song(tone, modes=("minor",), **ranges):
    return {"ranges": {**SHARED, **ranges}, "choices": {"root": [-4, -3, -2, -1, 0, 1, 2, 3], "mode": list(modes), "tone": [tone]}}


SONGS = {"concepts": {
    "pulse": _song((-1.8, -8, -12, -14, -14.5, -13.5), ("minor", "phrygian"), bpm=(141, 146), bass_drive=(8, 12), bass_top=(400, 700), bass_tail=(.9, 1.4),
                   bass_level=(1.3, 1.6), drum_level=(1, 1.15), live=(.1, .3), hat_pitch=(1, 4), pump=(.3, .5), space=(.03, .06)),
    "metal": _song((-1.8, -7, -11.5, -13, -14.5, -17.5), bpm=(152, 158), bass_drive=(15, 20), bass_top=(700, 1300), bass_tail=(.6, .9),
                   bass_level=(1.3, 1.7), drum_level=(1, 1.15), live=(.6, .9), drum_pitch=(-3, -1), pump=(.2, .4), space=(.04, .08)),
    "bounce": _song((-2, -6, -12, -14.5, -17, -16.5), ("minor", "dorian"), bpm=(143, 148), bass_drive=(10, 14), bass_top=(500, 900), bass_tail=(.35, .55),
                    bass_level=(1.2, 1.5), live=(.2, .5), pump=(.4, .6), space=(.05, .1)),
    "three": _song((-1.6, -7, -12, -13.5, -16, -17), bpm=(144, 150), bass_drive=(9, 14), bass_top=(450, 800), bass_tail=(1.1, 1.6),
                   bass_level=(1.2, 1.5), live=(.1, .4), drum_pitch=(0, 3), pump=(.6, .8), space=(.08, .14)),
    "sing": _song((-2, -6.5, -11.5, -15, -19, -20), ("phrygian", "minor", "dorian"), bpm=(148, 153), bass_drive=(10, 14), bass_top=(500, 900), bass_tail=(.5, .8),
                  bass_level=(1.4, 1.7), live=(.4, .7), pump=(.2, .4), space=(.08, .15)),
}}


# Vandal's dirt on the synths and drums. The 808, the tone and the space in a drop come from measuring real drops:
# the 808 stays level instead of dying away, and sits far above the synths. `room` is how far those step back.
VANDAL = dict(tune=(-30, 45), bass_drive=(9, 13), bass_top=(500, 1000), bass_tail=(2.2, 3.5), bass_level=(2.2, 2.8), drum_drive=(8, 12), drum_pitch=(-2, 1), crush=(.1, .3),
              ring=(.05, .2), pump=(.25, .5), space=(.06, .13), snare_ring=(400, 900), loudness=(-8.6, -7.8), live=(.35, .65), hat_pitch=(0, 3), room=(.5, .6))


def _dirty(**ranges):
    song = _song((-1.1, -8.5, -14.5, -16, -17.5, -15.5), **{**VANDAL, **ranges})
    song["choices"]["dirty"] = [.45]
    return song


DIRTY = {"concepts": {"wreck": _dirty(bpm=(145, 151)), "solo": _dirty(bpm=(152, 158)), "sprint": _dirty(bpm=(162, 170)),
                      "haunt": _dirty(bpm=(138, 143)), "crash": _dirty(bpm=(148, 154))}}


def recipe_for(artist, concept):
    recipe = RECIPES[artist]
    return recipe["concepts"][concept] if "concepts" in recipe else recipe


def concepts(artist):
    recipe = RECIPES[artist]
    return list(recipe["concepts"]) if "concepts" in recipe else recipe["choices"]["concept"]


RECIPES = {"slayr": DIRTY, "slayr-songs": SONGS, "slayr-dense": SLAYR, "slayr-melodic": MELODIC}
