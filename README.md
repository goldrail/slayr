# Rage Beat AI

An AI that writes, plays and mixes full rage beats in the style of underground artists, then gets better from ratings.

You ask for a beat. It comes up with a hook, builds chords and an 808 around it, picks instruments, plans out the song with buildups, drops and key changes, and mixes it into a finished track. You score it out of 10, and the next batch leans toward what you liked.

It isn't a prompt sent to somebody else's music generator. Every step, from the first note to the final clip, is code in this repo.

**Where it's at:** early. The first style is Slayr. It makes finished two-minute beats, and the sound is still being tuned by ear.

## How it makes a beat

1. **Melody.** It drafts 400 short hooks and scores each one on what makes a tune stick: small steps, a leap or two, repetition, one high point and a settled ending. The best one becomes the beat. Other parts only speak in the gaps, so they dance around the melody.
2. **Three worlds.** A is the main idea. B has a new key, chords, melody, groove and sounds. C brings A's melody back in a higher key.
3. **Song structure.** Each beat follows one of four layouts, built from intros, long buildups, fake drops, drops, 808 breaks, verses and piano breakdowns, plus EDM, dubstep, metal and drum and bass switches.
4. **808.** It has four versions of its line, from plain to wild, and its distortion grows as the song goes on.
5. **Sampling.** It writes its own video game style music, performs it slow and low, speeds it up, then chops, reverses and rearranges it.
6. **Sound.** Real recorded violins, brass, piano, harp, choir and drums play alongside coded synths.
7. **Mix.** Each layer gets its own space, the hook sits in front, and the whole beat is pushed into a clipper.

## How it learns

Every beat is saved with its settings, its random seed and its score in `beats/beats.json`. Settings from high-scoring beats get mixed together and nudged, with smaller nudges as scores go up. About one in five beats is a wild card, so it keeps trying new things.

This is a search guided by ratings, not a neural network. Written notes are saved, but only number scores change the next batch automatically.

## Use it

Built and tested on Python 3.13.

    pip install -r requirements.txt
    pip install --no-deps tinysoundfont

    python -m ragebeats make slayr -n 4
    python -m ragebeats rate "Halo" 7 "808 is hard, lead is too loud"
    python -m ragebeats list

Beats are saved as WAV files in `beats/`. Run the tests with `python -m pytest`.

## What's in here

| Path | What it does |
|---|---|
| `ragebeats/recipes.py` | The rules for each artist's style |
| `ragebeats/melody.py` | Writes the hook, the reply melody and the 808 line |
| `ragebeats/compose.py` | Song layouts, sections and layers |
| `ragebeats/voices.py`, `instruments.py` | Coded synths, 808 and drums |
| `ragebeats/studio.py`, `recorded.py` | Real recorded instruments |
| `ragebeats/sampler.py` | Makes and chops the samples |
| `ragebeats/render.py`, `dsp.py` | Mixing and effects |
| `ragebeats/learn.py` | Turns scores into the next batch |
| `docs/feedback.md` | What each round got wrong and what changed |

## Next

- Tune the Slayr style until beats score high every time
- Add Che, Lucy Bedroque, Playboi Carti, Ken Carson and Destroy Lonely, each with their own rules
- Possibly train a model on instrumentals used with permission

## Sounds and credits

- Studio recordings: [VSCO-2-CE](https://github.com/sgossner/VSCO-2-CE), [VCSL](https://github.com/sgossner/VCSL) and [virtuosity_drums](https://github.com/sfzinstruments/virtuosity_drums), all CC0. `tools/build_studio.py` prepares them.
- [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) by S. Christian Collins, free for making music. Its author can't confirm where every sample came from, so check that before selling this as software.

No songs by the artists named here are included or sampled. This project isn't connected to them.
