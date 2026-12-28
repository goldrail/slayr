"""The knobs for each artist. Ranges are searched by the learner, choices are picked per beat.

Tempos follow the measured tempos of Slayr's songs, which mostly sit between 143 and 157 BPM.
"""
SLAYR = {
    "ranges": {
        "bpm": (143, 157), "tune": (-20, 50), "bass_drive": (18, 34), "bass_top": (2200, 6500), "bass_tail": (.3, .9),
        "bass_level": (.85, 1.25), "synth_level": (.9, 1.3), "drum_level": (.85, 1.15), "drum_drive": (5, 15),
        "drum_pitch": (-4, 1), "hat_pitch": (-3, 4), "snare_zap": (150, 900), "snare_ring": (240, 1100), "ring": (0, .3),
        "crush": (0, .5), "pump": (.2, .6), "space": (.03, .16), "loudness": (-6.8, -5.2),
    },
    "choices": {
        "lane": ["rage", "melodic", "abstract"], "root": [-3, -2, -1, 0, 1, 2, 3], "line": [0, 1, 2, 3], "pair": [0, 1, 2],
        "grid": [0, 1, 2], "gate_shape": [0, 1, 2], "key_jump": [0, 0, 1, 2, -2],
    },
}
RECIPES = {"slayr": SLAYR}
