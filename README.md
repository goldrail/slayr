# Rage Beat AI

An AI that writes, plays and mixes full rage beats in the style of underground artists, then gets better from ratings.

You ask for a beat. It writes one short loop, turns it into a song with a real buildup and climax, picks synth sounds, and mixes a finished track. You score it out of 10, and the next batch leans toward what you liked.

It isn't a prompt sent to somebody else's music generator. Every step, from the first note to the final clip, is code in this repo.

**Where it's at:** early. The first style is Slayr. It makes finished beats of about a minute and a half, and the sound is still being tuned by ear.

## How it makes a beat

The method comes from watching Slayr and the producer waera open their own project files on stream. They work in 8 bar blocks, and nearly every block swaps the drums, the 808 or the melody.

1. **Loops.** Every beat has two different 4 bar loops in one key, plus a third made by chopping the first one and pitching it down an octave. Each has tall stacked chords, a lead simple enough to sing, a second melody that answers it, arps, and four 808 lines. Every note sits on the grid.
2. **Concept.** Guitar, strings, club, chop or glide. The concept decides which instruments show up and the order of the song, so one opens on a drop, another has a long intro with no drums.
3. **Song.** Nearly every 8 bar block changes something, and new parts come in halfway through. There are nine drum patterns, 11 or more parts per beat, and one key change at most. Tempo stays put, between 154 and 176 BPM.
4. **Buildup.** Eight bars. The snare roll speeds up from quarter notes to 32nds, layers pile on, the loop gets chopped shorter and shorter, the last bar climbs an octave, then it cuts to silence with one shout. The climax is the loudest part with the most layers.
5. **Sounds.** It plays the Surge XT synth, with 2,431 presets measured for brightness, attack, movement and more, next to recorded guitar, strings, piano and drums. Presets that wobble at their own speed are left out of the chords and lead, because they make a beat feel out of time. Recent presets aren't reused.
6. **Listening back.** It can render extra drafts, compare the finished audio, and throw away the ones that sound too alike.

## How it learns

Every beat is saved with its settings, its random seed and its score in `beats/beats.json`. Settings from high-scoring beats get mixed together and nudged, with smaller nudges as scores go up. Only beats made with the current method count, because older settings meant something else. About one in five beats is a wild card, so it keeps trying new things.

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
| `ragebeats/loop.py` | Writes the chords, melodies, 808 lines and drum patterns |
| `ragebeats/songs.py` | Five concepts that turn the loops into a song |
| `ragebeats/sounds.py`, `presets.json` | Picks synth presets by how they measure |
| `ragebeats/surge.py` | Plays the Surge XT synth |
| `ragebeats/fx.py`, `dsp.py` | Effects |
| `ragebeats/instruments.py`, `studio.py`, `recorded.py` | 808, drums and guitar |
| `ragebeats/mixdown.py` | Renders and mixes the beat |
| `tools/audition.py` | Measures every preset |
| `ragebeats/listen.py` | Compares finished beats and drops lookalikes |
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
