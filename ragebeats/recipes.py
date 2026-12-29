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
    "ranges": {**SLAYR["ranges"], "bpm": (148, 152), "tune": (-30, 10), "bass_drive": (4, 9), "bass_top": (400, 900), "drum_drive": (3, 6),
               "drum_pitch": (-1, 1), "crush": (0, .04), "pump": (.2, .4), "space": (.08, .16), "live": (.4, .8), "bass_level": (1.6, 2), "bass_tail": (.9, 1.4)},
    "choices": {"root": [-3, -2, -1, 0, 1, 2, 3], "concept": ["melodic"], "bounce": [True], "open_at": [14],
                "tone": [(-1.2, -7.2, -14.0, -16.5, -20.0, -18.5)]},                   # measured from the real drop
}
RECIPES = {"slayr": SLAYR, "slayr-melodic": MELODIC}
