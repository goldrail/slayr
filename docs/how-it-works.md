# How the AI decides and makes a beat

Everything below is code in `ragebeats/`. No other AI makes the music. To see every choice behind one beat, run:

    python -m ragebeats explain "Halo"

## The short version

    your scores > settings > chords > melody > 808 and drums > song layout > sounds > mix > finished beat > your score

## 0. It picks a kind of song: [`blueprints.py`](../ragebeats/blueprints.py)

The current style lives in [`dirty.py`](../ragebeats/dirty.py). It writes a one bar hook 800 times and keeps the most hummable by its own rules (it hammers a note, makes one jump, stays in a small range), says it three times with a new ending, then lets it fall home. The hook plays from the first second and is always the loudest synth. Everything except the 808 then goes through one shared distortion, so it sounds like one record instead of separate parts. When a drop lands the synths step back instead of piling up, and a long 808 and bright hats take the space. It has its own five kinds of song.

The older style, `slayr-songs`, also has five kinds, each worked out from a different Slayr song, and a batch uses a different one for every beat. The kind decides the riff, the sounds, the drums, the 808 rhythm and the order of the song. The steps below are the parts they all go through. Steps 2 to 4 describe the older `slayr-melodic` style where they name `melodic.py`; the five kinds do the same jobs inside `blueprints.py`.

## 1. It picks settings: [`learn.py`](../ragebeats/learn.py) and [`recipes.py`](../ragebeats/recipes.py)

`recipes.py` holds the limits for each style, such as 148 to 152 BPM or how distorted the 808 can get. `learn.py` picks values inside them.

- With no scores yet, it picks at random.
- With scores, it chooses two beats that scored 3 or higher, favouring the best ones, mixes their settings and nudges the result. Higher scores mean smaller nudges.
- Each kind of song only learns from its own scores.
- One time in five it ignores the scores and tries something random, so it doesn't get stuck.

Only number scores do this automatically. Written notes become code changes, logged in [feedback.md](feedback.md).

## 2. It writes the melody: `write_tune` in [`melodic.py`](../ragebeats/melodic.py), `write_hook` in [`loop.py`](../ragebeats/loop.py)

It writes thousands of random melodies, gives each one points, and keeps the winner. In the melodic style a tune earns points when:

- strong beats land on notes from the chord
- it mostly moves in small steps, with a few jumps
- it doesn't repeat the same note over and over
- it has one clear high point, in the third bar
- it ends somewhere that feels finished

## 3. It writes the 808 and drums: `write_808` in [`melodic.py`](../ragebeats/melodic.py)

The 808 follows the chords using one of four rhythms, with slides into the next chord. The spot where the clap lands always stays empty. The second hook uses a different rhythm from the first, and the verse uses a thinner one. Kicks land with the 808.

## 4. It lays out the song: `compose_melodic` in [`melodic.py`](../ragebeats/melodic.py), `arrange` in [`songs.py`](../ragebeats/songs.py)

Intro, buildup, hook, 16 bar verse, second hook, bridge, last hook, outro. In the verse the main melody drops out and only answers in the gaps, so there's room to rap. Before each big drop there's a short silence.

## 5. It makes the sounds: [`instruments.py`](../ragebeats/instruments.py), [`surge.py`](../ragebeats/surge.py), [`studio.py`](../ragebeats/studio.py)

The 808 is built from math in three layers: a deep sub, a distorted body that laptops and phones can play, and a knock at the front. Drums mix built sounds with real recordings. Piano and strings are recorded. In the grittier `slayr` style it also picks Surge XT presets by how they measure, and skips ones it used recently.

## 6. It mixes: [`mixdown.py`](../ragebeats/mixdown.py)

It plays each part, widens it left and right, ducks the 808 and music under each kick, turns the middle down in verses for a voice, matches the balance of bass and treble to a target, then pushes the volume.

## 7. It compares: [`listen.py`](../ragebeats/listen.py)

When it makes extra drafts, it measures the finished audio and throws away the ones that sound too much alike.

## What it can't do yet

It has no ears and no taste of its own. It follows rules, measurements and scores. It isn't a neural network.
