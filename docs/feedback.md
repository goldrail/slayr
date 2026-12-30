# Feedback log

What each round got wrong, and what changed because of it.

| Round | Beats | Feedback | What changed next |
|---|---|---|---|
| 1 | Lynx, Fang, Voltage, Cobalt | A tiny bit better than the AI site. Same synth every time, weak 808, needs sampling and real drops | Many instruments, harder 808, sample flipping, buildups with a silent cut before the drop |
| 2 | Lynx 2, Wraith, Havoc, Prism | Getting better, Havoc is the best. No clear melody, not enough variety, constant bass, fake-sounding synths | Hook writer, three worlds per beat, four layouts, 808 that develops, studio recordings |
| 3 | Havoc 2, Onyx, Static | Too happy, corny and cringe. All three sound alike. Too many key changes. Slayr has far more range: some melodic, some rage or abstract | Rebuilt: three separate styles, minor keys, out-of-key notes, one key change at most, a real synth with new sounds every beat, no orchestra |
| 4 | Vandal, Venom, Phantom | 6, 4 and 2 out of 10. Still similar, and made from a formula. Phantom is too abstract for Slayr | Removed the fixed layouts and the abstract style. Melody first, a planned journey per beat, four finishes, lookalikes thrown away |
| 5 | Orchid, Zephyr, Inferno | 3, 2, and "bad". Too complicated, out of time, awkward tempo, loud bass the whole way through, no buildup or climax | Rewrote the method from real production videos: one simple loop on the grid, 156 to 168 BPM, an 808 that drops out, one buildup and one climax |
| 6 | Saber | Too simple, weak buildup, not enough layers, doesn't change enough | Two loops plus a chopped one, 11 to 14 parts instead of 7, nine drum patterns, a change in nearly every 8 bar block, a much bigger buildup, five concepts with their own song order, less bass |
| 7 | Reaper, Nova, Quartz, Tempest, Marrow | Quartz's intro is not bad, but there's no solid melody and the drop is corny. Use the same sounds Slayr uses | One repeating hook picked from 1,500 drafts, Slayr's on-screen sound setup, chants, glass, crashes and club drums removed from the drop, tone matched to real instrumentals |
| 8 | Nimbus, Shiver, Hex, Eclipse, Sable | Eclipse is nice but its main part feels slow. All sound corny and plain, not like something Slayr would rap over. The melody should be clear from the very start. Study the producers | Hook from the first second, melodies that keep moving, chopped chords, texture loops, clashing plucks, wider mix, harder pumping, a verse with room to rap, faster drums |
| 9 | Eclipse 2, Talon, Mirage, Cinder, Comet | All too cringe and corny. Use the presets Slayr uses, and try recreating "Love Blur" | A second style, `slayr-melodic`, built and measured against "Love Blur" |
| 10 | Riot, Rogue, Blitz | Riot is all right and the buildup is fine, but the drop is horrible. Better 808s. None are rappable | New 808 with a knock and overtones, four 808 rhythms with slides, louder drums, a 16 bar verse with the lead out of the way |
| 11 | Riot 2, Dagger, Glacier | They all sound the same. Learn more about how Slayr's beats are made | They did share the same chords, instruments and layout. Replaced with five blueprints from five different songs |
| 12 | Ratchet, Halo, Magnet, Turbo, Sleet | All bad. Training a model was considered, then dropped: keep trying with code | Went back to the loud, dirty sound of Vandal and gave it a hook, a buildup and five layouts |
| 13 | Vertigo, Ember, Bruiser, Sirens, Bleach | The drops suck again | Measured three real drops second by second and rebuilt ours to match |
| 14 | The same five with new drops (Vertigo 2, Ember 2, Bruiser 2, Sirens 2, Bleach 2) | Waiting for scores | |

## Producers

Credits are from the [Half Blood](https://en.wikipedia.org/wiki/Half_Blood_(mixtape)) and [Avant Nova](https://en.wikipedia.org/wiki/Avant_Nova) pages. The methods come from tutorials made in each producer's style, not from the producers, except where it says so.

- **waera** ("Sloppy Joe", "Love Blur", "Never Go Down", "Brand New"): saw chords with one hit left out for bounce, the bass notes copied down an octave, leads with gaps, short staccato strings on the same chords, the whole melody slightly out of tune, simple drums, a snare roll every four bars. Uses FL Studio ([interview](https://ibreathemusicallday.substack.com/p/a-conversation-with-waera)). Tutorials: [1](https://www.youtube.com/watch?v=LZc7RVKGUh4), [2](https://www.youtube.com/watch?v=pLnEf4FKKsI)
- **M8I** ("Brain Fog", "Daytona", "Died but Came Back", "Nova"): [textured style](https://www.youtube.com/watch?v=ew-_4GsVLns) at 148 BPM with 26 tracks: gritty bass, a droning saw, a dense clashing pluck, a lead that runs in eighth notes, a fast octave-jumping arp, three texture loops, five snares, one long 808. [EDM style](https://www.youtube.com/watch?v=i1c_QTzWhT8) at 132 BPM: kick on every beat, open hat between, heavy pumping
- **Chris Marek** ("Flashout Freestyle", "I Got Taste", "Promise"): metal guitar, sirens, blown-out sound
- Others: Jackwya, 808toofly, Doxxmade, prettifun, Nxah, Kay Boba

## Movement

Rounds 1 to 8 were plain because the middle of the mix barely moved. Hits per second in a drop, measured off playback:

| | 250 to 800 Hz | 800 to 2500 Hz |
|---|---|---|
| BloodLuxe instrumentals | 1.2 to 3.3 | 1.2 to 2.2 |
| "party" (with vocals) | 4.7 | 3.5 |
| Eclipse | 0.3 | 0.2 |
| Round 9 drops | 0.7 to 2.6 | 0.1 to 2.6 |

"party" is 140 BPM and still feels fast, because the melody and hats never stop. Its intro is only about 3 dB quieter than its drop.

## "Love Blur", taken apart

Slayr and waera, 150 BPM. Sound names come from a [fan remake breakdown](https://www.youtube.com/watch?v=MS8IEtcCqC0), not the original project. We copy the method, never the melody.

| Theirs | Ours |
|---|---|
| Zenology: Pops Seq 1 | `POPS`, a synth that pops open and shuts |
| Zenology: AX Piano, Piano Thang | recorded grand piano |
| Serum 2: Xylo Pluck | `XYLO`, a struck wooden bar |
| Zenology: XV Strings | recorded strings |
| Zenology: Spartan (Luigi's Trap House bank) | `WARM`, a soft wide pad |
| Zenology: Guitar Pinch | sampled picked guitar |
| Vocal sample | not used |

Measured from the [instrumental](https://www.youtube.com/watch?v=a_AmxGIBrp0): the drop is about 14 to 16 dB louder than the intro, the melody is almost fully stereo, something hits on every beat, the 808 is long and steady, and a breakbeat carries the last 50 seconds. Hits per second in the drop, low band to high: 1.3, 1.4, 3.2, 2.6, 3.2, 5.5. Our first test: 2.1, 2.2, 2.8, 3.1, 3.1, 4.2.

## Five songs, measured

From instrumentals playing on YouTube. Tempos are close, not exact. Two were also checked against remake videos that show the notes: ["Never Go Down"](https://www.youtube.com/watch?v=VKw6eVKfUiQ) and ["Flashout Freestyle"](https://www.youtube.com/watch?v=Q34wp0mSFiw).

| Song | BPM | When the beat lands | 808 | How it moves |
|---|---|---|---|---|
| [Never Go Down](https://www.youtube.com/watch?v=t06OVfKgCiY) | 143 | 13 seconds | One note | Stays on for about 80 seconds straight |
| [Flashout Freestyle](https://www.youtube.com/watch?v=YcK4FVQIkXA) | 155 | Right away | One note | Cuts to 12 seconds of metal at 0:37 and 1:51, then comes back |
| [Sloppy Joe](https://www.youtube.com/watch?v=XfqQvLge2XQ) | 144 | Right away | Follows the stabs | Drops out around 0:40 and 1:20 (first 104 seconds measured) |
| [Brain Fog](https://www.youtube.com/watch?v=NDHnEF1XtxI) | 145 | About 40 seconds | Long and held | Three different beats, then a quiet ending |
| [Holding](https://www.youtube.com/watch?v=HWECfqx_4mw) | 150 | 13 seconds | One note | In and out: on, off, on, off, on, off |

Our earlier beats did the opposite: intros up to 38 seconds, a new chord every bar, an 808 that moved with it, and the same order every time.

How different our beats sound from each other, by the code's own measure (`listen.py`, higher is more different): round 11 averaged 0.78, round 12 averages 2.19.

## What a real drop does

Energy per band in dB, from the last seconds before the beat lands to the first seconds after. Measured off YouTube, so compare the changes and the gaps, not the raw numbers.

| | 20 to 90 Hz | 90 to 250 | 250 to 800 | 800 to 2500 | 2500 to 7000 | 7000 and up |
|---|---|---|---|---|---|---|
| Never Go Down, before | -27 | -33 | -29 | -36 | -39 | -43 |
| Never Go Down, drop | -18 | -31 | -34 | -35 | -35 | -32 |
| Holding, before | -41 | -41 | -30 | -34 | -36 | -41 |
| Holding, drop | -18 | -30 | -35 | -39 | -41 | -44 |
| Love Blur, before | -36 | -34 | -32 | -40 | -49 | -53 |
| Love Blur, drop | -19 | -27 | -35 | -36 | -40 | -38 |
| Our round 13 (Vertigo), drop | -19 | -21 | -22 | -25 | -28 | -33 |
| Our round 14 (Vertigo 2), drop | -16 | -24 | -30 | -32 | -33 | -33 |

In all three real songs the middle gets 3 to 5 dB QUIETER when the beat lands. The 808 sits about 16 dB above it and barely fades. In two of them the hats arrive 12 dB or more brighter. In round 13 we did the opposite: guitars and chords piled in, and the 808 sat only 3 dB above them.

## What the best scored beat had that later ones lost

Vandal got a 6, the highest score so far. Next to the later beats it was about 2 dB louder, it had 3 to 9 dB more energy between 250 and 800 Hz, its 808 was driven roughly twice as hard, and its textures were squelched and crushed. After round 7 the mixes were cleaned up to match released songs, and the notes turned to "plain" and "corny". One score is thin evidence, so this is a bet, not a fact.

Round 13 (`dirty.py`) goes back to Vandal's settings and tone. It adds what Vandal was missing: a hook from the first second that is always the loudest synth, a buildup, and five separate layouts. By `listen.py`'s measure the five differ by 1.67 on average, less than round 12 (2.19) and more than round 11 (0.78), because they share the same dirt.

## Why Riot's drop fell flat

Almost everything the drop added was below 90 Hz, which laptop speakers barely play. Above 250 Hz it was only about 2 dB louder than the intro. In Riot 2 it's 4 to 5 dB louder, and the 808 has overtones you can hear on small speakers. This moves away from the measured balance of "Love Blur" on purpose.

## Where the Slayr rules come from

- [Beat guide](https://ndacompany.de/guides/how-to-make-a-slayr-type-beat): tempo, major key, 7th chords, layering
- [The Fader interview](https://www.thefader.com/2026/03/12/slayr-half-blood-bloodluxe-digicore-rage-jim-legxacy): game soundtrack influence, and adding a rock part, a drum and bass part or a pitch shift to keep listeners hooked
- [Mixtape review](https://theneedledrop.com/album-reviews/slayr-half-blood-bloodluxe-mixtape-review/): hard-panned synths, metal riffs, harmonised guitar, beat switches
- [Listener review](https://www.albumoftheyear.org/user/idkwhatocallme/album/1572710-half-blood-bloodluxe/): EDM drops, 808 switches, vocal chops
- [Stinger's sound design breakdown](https://www.youtube.com/watch?v=MhPmRH_7wkI): borrowed notes, squelch chain, silences, half-step guitar
- [Step-by-step beat](https://www.youtube.com/watch?v=EsJfd1R6r3s): 140 to 145 BPM, bouncy saw chords, simple leads, panned toms
- [Dark "Turn It Up" beat](https://www.youtube.com/watch?v=O-b0I37BpN0): pulsing root, neighbour notes thrown across octaves, 808 switch
- [SoundCloud interview](https://soundcloud.com/stories/post/slayr-exclusive-interview-sound-advice): starts from melody and harmony, often on piano, and adds something new every 10 to 20 seconds
- [Complex profile](https://www.complex.com/music/a/antonio-johri/slayr-teenage-philly-rapper): more melodic than most rage, with rock interludes and EDM breakdowns
- [Neon Music review](https://neonmusic.co.uk/slayr-half-blood-bloodluxe-review): "Brain Fog" moves through three styles in about two minutes
- ["Sloppy Joe" style tutorial](https://www.youtube.com/watch?v=X94qwNmP5_c): piano first, notes off the grid, 808 follows the melody
- [Slayr making three beats on stream](https://www.youtube.com/watch?v=E9TXgLsTLes): chords placed by eye, hats with bounce, kick and 808 that stop to breathe
- ["Sloppy Joe" breakdown by waera](https://www.youtube.com/watch?v=0GQbN-KMYRI): tall chord stabs in Surge XT, a lead you can sing, 808 with rests, open hat repeats as tension, a silent cut before the next part
- [Slayr's 12 minute beat](https://www.youtube.com/watch?v=8bwJvEAxiOg): piano chords, the same chords stacked on more synths, one lead, one arp, one 808, arranged by muting parts
- [Dabo stream](https://www.youtube.com/watch?v=NU4uudLN4QY): hats follow the 808, swap the 808 before it gets annoying, take the bass down
- [BloodLuxe breakdown](https://www.youtube.com/watch?v=BmWNZWdRdiE): simple drums
- [Slayr teaching PlaqueBoyMax](https://www.youtube.com/watch?v=IgsGLtUBKUg): the arrangement view at 147 BPM, 8 bar blocks with 13 or more tracks muted and swapped
- [Slayr breaking down BloodLuxe](https://www.youtube.com/watch?v=ydyKr6VRUj8): an 80 bar project at 186 BPM that changes loop, drums or bass every 8 bars, with hits at every change
- [How Avant Nova was made](https://www.youtube.com/watch?v=E3kNN7lRBK8): first bar of a loop repeated, pitched down 12 and distorted, two 808s, acoustic drums mixed with modern ones, lows taken out of the melody so the 808 matters
- [waera's beat breakdowns](https://www.youtube.com/watch?v=1jl2PMbMEGs): counter melodies, a harder bass the second time the drop comes in, risers, chants and crowd noise
- [Buildup guide](https://www.edmprod.com/ultimate-guide-build-ups/): snare rolls that double in speed, rising filters, silence before the drop

## Measured tone

Energy in a drop, in dB below the total. "Sloppy Joe" and BloodLuxe instrumentals were measured while playing on YouTube, so treat these as close, not exact.

| | 20 to 90 Hz | 90 to 250 | 250 to 800 | 800 to 2500 | 2500 to 7000 | 7000 and up |
|---|---|---|---|---|---|---|
| Sloppy Joe | -1.6 | -6.7 | -12.2 | -14.6 | -17.5 | -17.2 |
| Vandal (scored 6) | -3.5 | -6.3 | -6.7 | -12.4 | -15.1 | -19.4 |
| Quartz | -4.9 | -8.1 | -9.9 | -6.2 | -8.3 | -15.4 |
| Target in round 8 | -1.3 | -7.5 | -12.5 | -15.0 | -18.5 | -19.5 |
| Target now, with more middle | -2.2 | -8.0 | -9.8 | -11.8 | -15.5 | -16.5 |

Quartz and the rest of its batch had far too much upper middle, which is the harsh, fake part of the sound.
