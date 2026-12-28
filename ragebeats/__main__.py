"""python -m ragebeats make slayr -n 4   |   rate "Name" 7 "notes"   |   list"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import soundfile as sf
from . import learn
from .dsp import SR
from .recipes import RECIPES
from .render import render

NAMES = ("Halo Vandal Sable Ratchet Nimbus Fang Mirage Turbo Cobalt Wraith Venom Prism Havoc Zephyr Onyx "
         "Static Ember Glacier Phantom Magnet Saber Voltage Orchid Riot Lynx Dagger Eclipse Quartz Inferno").split()


def make_one(job):
    name, artist, p, seed, folder = job
    audio, _, _ = render(p, RECIPES[artist], seed)
    sf.write(folder / f"{name}.wav", audio, SR, subtype="PCM_16")
    return job


def main():
    ap = argparse.ArgumentParser(prog="ragebeats", description=__doc__)
    ap.add_argument("--dir", default="beats", type=Path)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("artist", choices=RECIPES)
    m.add_argument("-n", type=int, default=4)
    m.add_argument("--seed", type=int)
    r = sub.add_parser("rate")
    r.add_argument("name")
    r.add_argument("score", type=float)
    r.add_argument("notes", nargs="?", default="")
    sub.add_parser("list")
    a = ap.parse_args()
    a.dir.mkdir(parents=True, exist_ok=True)
    book = a.dir / "beats.json"
    data = learn.load(book)

    if a.cmd == "rate":
        key = next((k for k in data["beats"] if k.lower() == a.name.lower()), None)
        if key is None or not 0 <= a.score <= 10:
            raise SystemExit("Need a beat name from `list` and a score from 0 to 10.")
        data["beats"][key].update(score=a.score, notes=a.notes)
        learn.save(book, data)
    elif a.cmd == "list":
        for k, b in data["beats"].items():
            print(f'{k:12} {b["artist"]:8} {b["params"]["bpm"]} BPM  score: {b.get("score")}  {b.get("notes", "")}')
    else:
        rng = np.random.default_rng(a.seed)
        recipe, past = RECIPES[a.artist], learn.history(data, a.artist)
        jobs = []
        decks = {k: list(rng.permutation(len(v))) for k, v in recipe["choices"].items() if "voice" in k or k in ("form", "ensemble", "shift")}
        for _ in range(a.n):
            taken = set(data["beats"]) | {j[0] for j in jobs}
            free = [x for x in NAMES if x not in taken]
            name = free[int(rng.integers(len(free)))] if free else f"Beat {len(taken) + 1}"
            jobs.append((name, a.artist, learn.next_params(recipe, past, rng), int(rng.integers(2 ** 31)), a.dir))
            if not past:                            # nothing learned yet: make the batch as varied as possible
                for k, deck in decks.items():
                    jobs[-1][2][k] = recipe["choices"][k][deck[len(jobs) % len(deck)]]
        with ProcessPoolExecutor(max_workers=3) as pool:
            for name, artist, p, seed, _ in pool.map(make_one, jobs):
                data["beats"][name] = {"artist": artist, "seed": seed, "params": p, "score": None}
                learn.save(book, data)
                print(f"{name}: {p['bpm']} BPM -> {a.dir / (name + '.wav')}")


if __name__ == "__main__":
    main()
