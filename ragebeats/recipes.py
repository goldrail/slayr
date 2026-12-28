"""What each artist lane is allowed to do. Numbers are (low, high) ranges the
learner searches inside; choices are picked per beat.

Sources for the Slayr lane: major key, 140-160 BPM, 7th chords moving 1-6-7 or
1-7-6, two or three layers on the same chords, held lead with an octave copy,
short hard 808 on the roots, simple hats, snare roll in the last two bars.
Reviews and interviews add: EDM and dubstep drops mid-song, 808-only switches,
chopped samples and vocals, violins, metal guitar, arpeggios in both ears, and
something new every few seconds (an idea Slayr took from game soundtracks).
For variety Slayr describes adding a rock part, a drum and bass part or a pitch shift.
Reviewers also hear fast slot-machine arpeggios, hard-panned synths, harmonised guitar
and long transitions between ideas.
"""

SLAYR = {
    "ranges": {
        "bpm": (144, 160),
        "detune": (0.10, 0.32),         # width/grit of the saws
        "bright": (2800, 8500),         # synth filter opening, Hz
        "glide": (0.012, 0.07),         # lead slide time, s
        "synth_drive": (2, 11),         # dB into the synth-bus distortion
        "crush": (0.0, 0.35),
        "gate": (0.0, 0.75),            # rhythmic chopping of the pad
        "bass_drive": (18, 36),
        "bass_top": (3000, 7500),
        "bass_tail": (0.35, 1.0),
        "bass_level": (0.8, 1.2),
        "drum_drive": (3, 14),
        "ring": (0.0, 0.25),
        "drum_level": (0.8, 1.2),
        "synth_level": (0.8, 1.3),
        "pad_level": (0.25, 0.7),
        "bell_level": (0.1, 0.5),
        "lead_level": (0.85, 1.25),
        "chop_level": (0.15, 0.45),
        "sample_level": (0.45, 0.95),
        "busy": (0.25, 0.8),            # 808/kick/hat density
        "stutter": (0.2, 0.9),
        "space": (0.08, 0.3),
        "loudness": (-7.5, -6.0),       # LUFS target
    },
    "choices": {
        "root": [0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11],
        "progression": [(0, 5, 6, 0), (0, 6, 5, 6), (0, 5, 6, 4), (0, 6, 5, 4), (3, 4, 5, 0), (5, 3, 0, 4)],
        "stab": [0, 1, 2, 3, 4],
        "hat": [0, 1, 2],
        "lead_shape": [0, 1, 2, 3, 4, 5],
        "chord_voice": ["punch_chord", "brass", "hoover", "zap_pluck", "orchestra_hit", "organ"],
        "chord_voice2": ["guitar", "strings", "e_piano", "piano", "church_organ"],
        "pad_voice": ["choir", "tremolo", "pad"],
        "lead_voice": ["glide", "violin", "brass", "guitar", "choir", "siren"],
        "arp_voice": ["music_box", "harp", "piano", "zap_pluck", "pizzicato"],
        "arp_voice2": ["e_piano", "pizzicato", "bell", "zap_pluck", "harp"],
        "counter_voice": ["violin", "flute", "brass", "choir", "e_piano"],
        "form": ["climb", "flip", "fakeout", "twoface"],
        "shift": [3, -3, 5, -4, 2],         # key of the B world, in semitones from the start
        "lift": [1, 2, 3],                  # how far the last part jumps up
        "ensemble": ["battle", "town", "save_room", "final_boss", "sky_level"],
        "sample_up": [3, 4, 5, 7],
        "flip": [0, 1, 2, 3, 4],
        "silence": [2, 4],
    },
    "scale": (0, 2, 4, 5, 7, 9, 11),
}

RECIPES = {"slayr": SLAYR}
