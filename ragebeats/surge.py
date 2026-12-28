"""Plays presets from Surge XT, a free open-source synth (https://surge-synthesizer.github.io).

Set SURGE_VST3 and SURGE_DATA if it isn't installed in the usual place."""
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
import numpy as np
from .dsp import SR

_PLUGINS = [os.environ.get("SURGE_VST3"), "/Library/Audio/Plug-Ins/VST3/Surge XT.vst3", "/usr/lib/vst3/Surge XT.vst3"]
_DATA = [os.environ.get("SURGE_DATA"), "/Library/Application Support/Surge XT", "/usr/share/surge-xt"]
_first = lambda paths: next((Path(p) for p in paths if p and Path(p).exists()), None)
PLUGIN, DATA = _first(_PLUGINS), _first(_DATA)
_ABC = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"
_synth = None
_loaded = None


def _encode(data):
    """JUCE's own base64: six bits at a time, lowest bits first."""
    bits = np.unpackbits(np.frombuffer(data, np.uint8), bitorder="little")
    bits = np.concatenate([bits, np.zeros(-len(bits) % 6, np.uint8)]).reshape(-1, 6)
    return f"{len(data)}." + "".join(_ABC[i] for i in bits @ (1 << np.arange(6)))


def presets():
    """{'Leads/Name': path} for every factory and third-party preset."""
    out = {}
    for root in ("patches_factory", "patches_3rdparty"):
        for f in sorted((DATA / root).rglob("*.fxp")):
            out[str(f.relative_to(DATA / root).with_suffix(""))] = f
    return out


@lru_cache(1)
def _paths():
    return presets()


def load(name):
    global _synth, _loaded
    if _synth is None:
        import pedalboard
        if PLUGIN is None:
            raise RuntimeError("Surge XT isn't installed. See README.")
        _synth = pedalboard.load_plugin(str(PLUGIN), plugin_name="Surge XT")
    if name != _loaded:
        patch = _paths()[name].read_bytes()[60:]                     # skip the .fxp header
        xml = ('<?xml version="1.0" encoding="UTF-8"?> <VST3PluginState><IComponent>' + _encode(patch)
               + "</IComponent></VST3PluginState>").encode()
        _synth.raw_state = b"VC2!" + len(xml).to_bytes(4, "little") + xml + b"\0"
        _loaded = name
        _synth([], duration=0.1, sample_rate=SR, num_channels=2, reset=False)     # let the preset settle


def play(name, notes, total):
    """notes = [(start s, length s, midi, velocity)]. Returns stereo audio of `total` seconds."""
    from mido import Message
    load(name)
    lead = 0.05                                                      # notes at exactly zero get lost
    events = []
    for s, d, m, v in notes:
        events += [Message("note_on", note=int(m), velocity=int(v), time=float(s) + lead),
                   Message("note_off", note=int(m), velocity=0, time=float(s + d) + lead)]
    events.sort(key=lambda e: (e.time, e.type == "note_on"))
    out = _synth(events, duration=float(total) + lead, sample_rate=SR, num_channels=2, reset=False).T.astype(float)
    _synth([], duration=0.6, sample_rate=SR, num_channels=2, reset=True)          # clear tails for the next call
    return np.nan_to_num(out[int(lead * SR):])
