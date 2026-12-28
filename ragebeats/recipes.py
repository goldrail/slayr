"""The knobs for each artist. Ranges are searched by the learner, choices are picked per beat.

SLAYR comes from watching Slayr and waera build beats on screen, plus the measured tempos of the songs.
Fast enough to clearly be a fast song: 156 to 168 BPM.
"""
SLAYR = {
    "ranges": {
        "bpm": (156, 168), "tune": (-20, 50), "chord_drive": (2, 6), "lead_drive": (2, 6),
        "bass_drive": (8, 20), "bass_top": (900, 2400), "bass_tail": (.25, .5), "bass_level": (.85, 1.15),
        "synth_level": (.9, 1.15), "drum_level": (.9, 1.1), "drum_drive": (4, 10), "drum_pitch": (-2, 2), "hat_pitch": (-2, 4),
        "snare_zap": (150, 700), "snare_ring": (240, 700), "ring": (0, .05), "crush": (0, .25), "pump": (.2, .45),
        "space": (.05, .14), "loudness": (-8, -7), "live": (.2, .7), "air": (1, 4),
    },
    "choices": {
        "root": [-3, -2, -1, 0, 1, 2, 3], "motion": ["swap", "long"], "opening": ["lead", "chords", "cold"], "bounce": [True, False],
        "open_at": [0, 10, 14], "guitar": [True, True, False], "key_jump": [0, 0, 1, 2],
    },
}
RECIPES = {"slayr": SLAYR}
