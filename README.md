# Rage Beat AI

An AI that writes, plays and mixes full rage beats in the style of underground artists, then gets better from ratings.

You ask for a beat. It writes a melody first, plans its own journey for that melody, chooses synth sounds it hasn't used before, and mixes a finished track. You score it out of 10, and the next batch leans toward what you liked.

It isn't a prompt sent to somebody else's music generator. Every step, from the first note to the final clip, is code in this repo.

**Where it's at:** early. The first style is Slayr. It makes finished beats of about a minute and a half, and the sound is still being tuned by ear.

## How it makes a beat

There is no song template. Early versions had one, and every beat came out sounding like the same formula.

1. **Idea.** It picks a mood and chords, drafts 400 melodies and keeps the best. Notes are played slightly off the grid, the way Slayr's producers place them, and the 808 follows the melody.
2. **Journey.** There are 17 kinds of scene, such as solo piano, rage, half-step metal, twin guitars, a club section, dubstep, breakbeats and near-silence. It drafts thousands of routes through them, drops the shapeless ones, and keeps the one least like any beat it made before. Something changes every few bars, tempo stays put, and there's one key change at most.
3. **Comebacks.** When a scene returns, it has to come back with new layers.
4. **Sounds.** It plays the Surge XT synth, with 2,431 presets measured for brightness, attack, movement, width and more. A preset is never reused in a later beat. A different instrument leads each beat in a batch.
5. **Finish.** Each beat is glossy, fried, raw or dusk, which changes its drums, 808, dirt and brightness.
6. **Listening back.** It renders extra drafts, compares the finished audio, and throws away the ones that sound too alike.

## How it learns

Every beat is saved with its settings, its random seed and its score in `beats/beats.json`. Settings from high-scoring beats get mixed together and nudged, with smaller nudges as scores go up. Scores also teach the planner which scenes to use more. About one in five beats is a wild card, so it keeps trying new things.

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
| `ragebeats/melody.py` | Writes the melody, chords and feel |
| `ragebeats/songs.py` | Plans the journey and writes every scene |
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
