# Rage Beat AI

An AI that writes, plays and mixes full rage beats in the style of underground artists, then gets better from ratings.

You ask for a beat. It writes one short loop, turns it into a song with a real buildup and climax, picks synth sounds, and mixes a finished track. You score it out of 10, and the next batch leans toward what you liked.

It isn't a prompt sent to somebody else's music generator. Every step, from the first note to the final clip, is code in this repo.

**Where it's at:** early. The first style is Slayr. It makes finished beats of about a minute and a half, and the sound is still being tuned by ear.

**Want to know how it thinks?** Read [how the AI decides and makes a beat](docs/how-it-works.md). Finished beats are in [`songs/`](songs).

## How it makes a beat

The method comes from watching Slayr and the producer waera open their own project files on stream. They work in 8 bar blocks, and nearly every block swaps the drums, the 808 or the melody.

1. **Chords.** Two different loops per beat, in minor or a darker scale with a half step above home. A piano holds the chords while the synths play them chopped, with holes for bounce.
2. **The hook.** One two bar melody that plays from the first second. Some keep moving in eighth notes the whole time, others leave gaps. The code drafts 1,500, scores each on how singable it is, and keeps the best. It repeats, and only the last ending changes.
3. **Song.** Five kinds: guitar, waera, texture, piano and stab. Each decides who plays the chords, who plays the hook, and the order of the song. Every 8 bar block mutes, adds or swaps something, and most have a verse where the lead steps back so there's room to rap. Tempo stays put, between 156 and 172 BPM.
4. **Buildup and drop.** Eight bars where the snare roll speeds up, the loop gets chopped shorter and the pitch climbs, then half a bar of silence before everything lands.
5. **Layers.** Modelled on beats in the style of M8I and waera: a gritty bass drone, clashing plucks, a fast line that jumps octaves, five snares in odd places, and texture loops made by shuffling, reversing and crushing the beat itself. Most synths are played twice, once per ear, for width. It plays the Surge XT synth next to recorded piano, guitar, strings and drums. Recent presets aren't reused.
6. **Tone matching.** Slayr's released music was measured for how much bass, middle and treble it carries. Every beat gets one smooth EQ curve that moves it to the same balance.
7. **Listening back.** It can render extra drafts, compare the finished audio, and throw away the ones that sound too alike.

There is also a warm, clean style, `slayr-melodic`, built and measured against "Love Blur": 150 BPM, piano, pops and xylophone playing one busy tune, a hard 808, and a 16 bar verse with room to rap. The tune is new every time.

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
    python -m ragebeats make slayr-melodic -n 3
    python -m ragebeats rate "Halo" 7 "808 is hard, lead is too loud"
    python -m ragebeats explain "Halo"        # every decision behind that beat
    python -m ragebeats list

Beats are saved as WAV files in `beats/`. Run the tests with `python -m pytest`.

## What's in here

| Path | What it does |
|---|---|
| `ragebeats/recipes.py` | The range of settings for each artist |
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
