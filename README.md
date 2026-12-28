# Rage Beat AI

An AI that writes, plays and mixes full rage beats in the style of underground artists, then gets better from ratings.

You ask for a beat. It picks a style, writes the riff, 808 and drums as short patterns, chooses synth sounds it hasn't used before, arranges everything into buildups and drops, and mixes a finished track. You score it out of 10, and the next batch leans toward what you liked.

It isn't a prompt sent to somebody else's music generator. Every step, from the first note to the final clip, is code in this repo.

**Where it's at:** early. The first style is Slayr. It makes finished beats of about a minute and a half, and the sound is still being tuned by ear.

## How it makes a beat

1. **Style.** Slayr's songs aren't one sound, so there are three lanes. *Rage* is a pulsing root note, clashing neighbour notes and half-step guitar. *Melodic* is bouncy saw chords with a simple lead. *Abstract* is squelchy textures and rhythms that pull against the drums.
2. **Patterns.** It writes four-bar patterns for each part, with notes left out on purpose so they bounce. Tempo never changes, and a beat gets one key change at most.
3. **808.** A main line that goes silent at the end of every other bar, plus a faster switch-up.
4. **Sounds.** It plays the Surge XT synth. 2,431 presets were measured for brightness, attack, movement, width and more. It filters out names that suggest toy or game sounds, then picks presets unlike any used in earlier beats.
5. **Effects.** A squelch chain (fast resonant filter, phaser, spectral gate, compression, distortion), stutters, tape stops and reversed screams.
6. **Drums.** Each beat builds its own kit from coded hits layered with real recorded drums.
7. **Mix.** The music ducks under the kick, and the whole beat is pushed into a clipper.

## How it learns

Every beat is saved with its settings, its random seed and its score in `beats/beats.json`. Settings from high-scoring beats get mixed together and nudged, with smaller nudges as scores go up. Each style learns from its own scores. About one in five beats is a wild card, so it keeps trying new things.

This is a search guided by ratings, not a neural network. Written notes are saved, but only number scores change the next batch automatically.

## Use it

Built and tested on Python 3.13.

    pip install -r requirements.txt
    pip install --no-deps tinysoundfont

Install [Surge XT](https://surge-synthesizer.github.io/), then point the code at it:

    export SURGE_VST3="/path/to/Surge XT.vst3"
    export SURGE_DATA="/path/to/surge-xt"      # the folder holding the factory and third-party patches

So far this has only been run on Linux. Then:

    python -m ragebeats make slayr -n 4
    python -m ragebeats rate "Halo" 7 "808 is hard, lead is too loud"
    python -m ragebeats list

Beats are saved as WAV files in `beats/`. Run the tests with `python -m pytest`.

## What's in here

| Path | What it does |
|---|---|
| `ragebeats/recipes.py` | The range of settings for each artist |
| `ragebeats/songs.py` | Writes the patterns and arrangement for each style |
| `ragebeats/sounds.py`, `presets.json` | Picks synth presets by how they measure |
| `ragebeats/surge.py` | Plays the Surge XT synth |
| `ragebeats/fx.py`, `dsp.py` | Effects |
| `ragebeats/instruments.py`, `studio.py`, `recorded.py` | 808, drums and guitar |
| `ragebeats/mixdown.py` | Renders and mixes the beat |
| `tools/audition.py` | Measures every preset |
| `ragebeats/learn.py` | Turns scores into the next batch |
| `docs/feedback.md` | What each round got wrong and what changed |

## Next

- Tune the Slayr style until beats score high every time
- Add Che, Lucy Bedroque, Playboi Carti, Ken Carson and Destroy Lonely, each with their own rules
- Possibly train a model on instrumentals used with permission

## Sounds and credits

- [Surge XT](https://github.com/surge-synthesizer/surge), an open-source synth (GPL-3). It isn't included here.
- Studio recordings: [VSCO-2-CE](https://github.com/sgossner/VSCO-2-CE), [VCSL](https://github.com/sgossner/VCSL) and [virtuosity_drums](https://github.com/sfzinstruments/virtuosity_drums), all CC0. `tools/build_studio.py` prepares them.
- [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) by S. Christian Collins, free for making music. Its author can't confirm where every sample came from, so check that before selling this as software.

No songs by the artists named here are included or sampled. This project isn't connected to them.
