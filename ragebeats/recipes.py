"""The knobs for each artist. Ranges are searched by the learner, choices are picked per beat.

Tempos follow the measured tempos of Slayr's songs, which mostly sit between 143 and 157 BPM.
"""
SLAYR = {
    "ranges": {
        "bpm": (138, 164), "tune": (-20, 50), "bass_drive": (18, 34), "bass_top": (2200, 6500), "bass_tail": (.3, .9),
        "bass_level": (.85, 1.25), "synth_level": (.9, 1.3), "drum_level": (.85, 1.15), "drum_drive": (5, 15),
        "drum_pitch": (-4, 1), "hat_pitch": (-3, 4), "snare_zap": (150, 900), "snare_ring": (240, 1100), "ring": (0, .3),
        "crush": (0, .5), "pump": (.2, .6), "space": (.03, .16), "loudness": (-6.8, -5.2), "loose": (.3, 1.0),
    },
    "choices": {
        "root": [-3, -2, -1, 0, 1, 2, 3], "mode": ["minor", "minor", "phrygian", "harmonic", "dorian"],
        "signature": ["PIANO", "GUITAR_LEAD", "lead", "pluck", "saw"], "gate_shape": [0, 1, 2], "finish": ["glossy", "fried", "raw", "dusk"], "wobble": [2, 3, 4, 6],
        "key_jump": [0, 0, 1, 2, -2],
    },
    # how often the planner reaches for each scene, before scores have taught it anything
    "taste": {"rage": 1.7, "hook": 1.7, "metal": 1.5, "duel": 1.3, "siren": 1.2, "stripped": 1.2, "wobble": .8, "ghosts": .7, "swell": .7},
}
# The overall character of a beat: how dirty, how bright, which drums, what kind of 808. `synth` scales part distortion,
# `live` is recorded versus coded drums, `air` is dB of treble, `dark` is a lowpass on the music.
FINISHES = {
    "glossy": dict(synth=.45, live=.1, air=6, dark=18000, width=1.7, fry=0, set=dict(bass_drive=13, bass_top=2200, bass_tail=.95, crush=0, ring=0, space=.17, drum_drive=5, snare_zap=850, hat_pitch=5, drum_pitch=2)),
    "fried": dict(synth=2.4, live=.35, air=4, dark=14000, width=1.0, fry=.55, set=dict(bass_drive=44, bass_top=7500, bass_tail=.38, crush=.65, ring=.3, space=.03, drum_drive=20, snare_zap=300, hat_pitch=0, drum_pitch=-2)),
    "raw": dict(synth=1.0, live=1.0, air=2, dark=12000, width=1.25, fry=.12, set=dict(bass_drive=24, bass_top=3500, bass_tail=.5, crush=.1, ring=0, space=.1, drum_drive=9, snare_zap=150, hat_pitch=-2, drum_pitch=0)),
    "dusk": dict(synth=.8, live=.5, air=-3, dark=3600, width=1.4, fry=.2, set=dict(bass_drive=16, bass_top=1500, bass_tail=1.1, crush=.25, ring=.1, space=.22, drum_drive=6, snare_zap=200, hat_pitch=-4, drum_pitch=-5)),
}
RECIPES = {"slayr": SLAYR}
