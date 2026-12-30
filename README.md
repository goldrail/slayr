# Rage Beat AI

An AI that writes, plays and mixes full rage beats in the style of underground artists, then gets better from ratings.

You ask for a beat. It writes one short loop, turns it into a song with a real buildup and climax, picks synth sounds, and mixes a finished track. You score it out of 10, and the next batch leans toward what you liked.

It isn't a prompt sent to somebody else's music generator. Every step, from the first note to the final clip, is code in this repo.

**Where it's at:** early. The first style is Slayr. It makes finished beats of about a minute and a half, and the sound is still being tuned by ear.

**Want to know how it thinks?** Read [how the AI decides and makes a beat](docs/how-it-works.md). Finished beats are in [`songs/`](songs).

## How it makes a beat

The current style (`dirty.py`) starts from the best scored beat so far: loud, distorted, with guitars and a growling 808. It makes five kinds of song: a wrecked rage beat, a guitar led one, a fast one, a slow heavy one, and one that starts on piano and gets smashed.

The style before it is still there as `slayr-songs`. It has five blueprints, each worked out from a different real song. They have their own tempo, riff, sounds, 808, drums and layout.

| Kind | Worked out from | What it does |
|---|---|---|
| `pulse` | "Never Go Down" | One note hammered in a rhythm, a plucked sequence, a huge octave stab, claps twice a bar |
| `metal` | "Flashout Freestyle" | An odd plinking riff over the 808 from the first second, then real guitars and double kicks take over |
| `bounce` | "Sloppy Joe" | Tall chord stabs with a hole in the rhythm and a lead you can sing |
| `three` | "Brain Fog" | Three beats in one: driving synth bass, dark trap, club ending |
| `sing` | "Holding" | One soft guitar line that never stops, dropping in and out over a hard 808 |

What they share: the 808 stays on one note or close to it, the chords barely move, the beat arrives within 14 seconds, and there are at least 16 bars with room to rap. Every riff is written from scratch, and nothing from the real songs is copied.

After writing the song it plays every part, mixes it, matches the balance of bass and treble to the song the blueprint came from (with a bit more punch for small speakers), and can throw away drafts that sound alike.

Two older styles are still here: `slayr-dense` (many layers) and `slayr-melodic` (after "Love Blur").

## How it learns

Every beat is saved with its settings, its random seed and its score in `beats/beats.json`. Settings from high-scoring beats get mixed together and nudged, with smaller nudges as scores go up. Each kind of song learns only from its own scores. Only beats made with the current method count, because older settings meant something else. About one in five beats is a wild card, so it keeps trying new things.

This is a search guided by ratings, not a neural network. Written notes are saved, but only number scores change the next batch automatically.

## Use it

Built and tested on Python 3.13.

    pip install -r requirements.txt
    pip install --no-deps tinysoundfont

Install [Surge XT](https://surge-synthesizer.github.io/), then point the code at it:

    export SURGE_VST3="/path/to/Surge XT.vst3"
    export SURGE_DATA="/path/to/surge-xt"      # the folder holding the factory and third-party patches

So far this has only been run on Linux. Then:

    python -m ragebeats make slayr -n 5                  # one of each kind
    python -m ragebeats make slayr -n 3 --concept metal   # three of one kind
    python -m ragebeats rate "Halo" 7 "808 is hard, lead is too loud"
    python -m ragebeats explain "Halo"        # every decision behind that beat
    python -m ragebeats list

Beats are saved as WAV files in `beats/`. Run the tests with `python -m pytest`.

## What's in here

| Path | What it does |
|---|---|
| `ragebeats/recipes.py` | The range of settings for each artist |
| `ragebeats/dirty.py` | The current style: five dirty kinds of song built from the best scored beat |
| `ragebeats/blueprints.py` | The five kinds of song |
| `ragebeats/loop.py` | Writes the chords, melodies, 808 lines and drum patterns |
| `ragebeats/songs.py` | Five concepts that turn the loops into a song |
| `ragebeats/melodic.py` | The warm style |
| `ragebeats/sounds.py`, `presets.json` | Picks synth presets by how they measure |
| `ragebeats/surge.py` | Plays the Surge XT synth |
| `ragebeats/fx.py`, `dsp.py` | Effects |
| `ragebeats/instruments.py`, `studio.py`, `recorded.py` | 808, drums and guitar |
| `ragebeats/mixdown.py` | Renders and mixes the beat |
| `tools/audition.py` | Measures every preset |
| `ragebeats/listen.py` | Compares finished beats and drops lookalikes |
| `ragebeats/learn.py` | Turns scores into the next batch |
| `ragebeats/explain.py` | Prints what the AI decided for a beat |
| `docs/how-it-works.md` | The whole process, step by step |
| `songs/` | A few finished beats |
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
