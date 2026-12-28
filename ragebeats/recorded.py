"""Real recorded instruments from the GeneralUser GS sound bank (sounds/)."""
from pathlib import Path
import numpy as np
from .dsp import SR, distort, lowpass

BANK = Path(__file__).resolve().parent.parent / "sounds" / "GeneralUser-GS.sf2"
_synth = None

PROGRAMS = {"piano": 0, "harp": 46, "strings": 48, "tremolo": 44, "violin": 40, "pizzicato": 45, "choir": 52,
            "brass": 61, "church_organ": 19, "music_box": 10, "orchestra_hit": 55, "e_piano": 5, "flute": 73, "taiko": 116}


def _play(program, notes, dur, tail, velocity=112):
    global _synth
    if _synth is None:
        import tinysoundfont
        _synth = tinysoundfont.Synth(samplerate=SR, gain=-6)
        _synth.bank = _synth.sfload(str(BANK))
    _synth.program_select(0, _synth.bank, 0, program)
    for m in notes:
        _synth.noteon(0, int(round(m)), velocity)
    held = np.frombuffer(_synth.generate(int(dur * SR)), np.float32).reshape(-1, 2).astype(float)
    for m in notes:
        _synth.noteoff(0, int(round(m)))
    rest = np.frombuffer(_synth.generate(int(tail * SR)), np.float32).reshape(-1, 2).astype(float)
    _synth.sounds_off()
    _synth.generate(2048)                          # flush, so the next note starts from silence
    fade = np.linspace(1, 0, len(rest))[:, None]
    return np.vstack([held, rest * fade])


def instrument(name):
    def voice(note, dur, rng, p):
        return _play(PROGRAMS[name], [note], dur, 0.35)
    voice.__name__ = name
    return voice


def guitar(note, dur, rng, p):
    """Recorded guitar power chord, driven through extra distortion and a cab filter."""
    x = _play(30, [note, note + 7, note + 12], dur, 0.05)
    x = distort(x, 16, "tanh")
    x = lowpass(x, 5200, 0.1)
    return np.column_stack([x[:, 0], np.roll(x[:, 1], int(0.011 * SR))])   # doubled left and right


def guitar_lead(note, dur, rng, p):
    """Single-note distorted lead, for solos and harmonised lines."""
    return lowpass(distort(_play(29, [note], dur, 0.08), 18, "tanh"), 6000, 0.1)


RECORDED = {n: instrument(n) for n in PROGRAMS} | {"guitar": guitar, "guitar_lead": guitar_lead} if BANK.exists() else {}
