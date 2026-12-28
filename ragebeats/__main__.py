"""python -m ragebeats make slayr -n 4   |   rate "Name" 7 "notes"   |   list"""
import argparse
import os
import subprocess
import sys
from pathlib import Path
import numpy as np
from . import learn
from .recipes import RECIPES
from .songs import LANES

NAMES = ("Halo Vandal Mercy Cinder Reaper Vertigo Sable Ratchet Nimbus Fang Mirage Turbo Cobalt Wraith Venom Prism Havoc Zephyr Onyx "
         "Static Ember Glacier Phantom Magnet Saber Voltage Orchid Riot Lynx Dagger Eclipse Quartz Inferno").split()


def compose(p, seed):
    return LANES[p["lane"]](p, np.random.default_rng(seed))


def render_file(job, out):
    """Runs in its own process, because each one needs its own copy of the synth."""
    import soundfile as sf
    from .dsp import SR
    from .mixdown import render
    audio, _ = render(compose(job["params"], job["seed"]), job["params"], job["seed"])
    sf.write(out, audio, SR, subtype="PCM_16")
    sys.stdout.flush()
    os._exit(0)                                     # the synth plugin can hang on a normal exit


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
    one = sub.add_parser("render")
    one.add_argument("name")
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
    elif a.cmd == "render":
        render_file(data["beats"][a.name], a.dir / f"{a.name}.wav")
    else:
        from .mixdown import pick_presets
        rng = np.random.default_rng(a.seed)
        recipe = RECIPES[a.artist]
        lanes = list(rng.permutation(recipe["choices"]["lane"]))
        made = []
        for k in range(a.n):
            lane = str(lanes[k % len(lanes)])                                    # one of each style before repeats
            p = learn.next_params(recipe, learn.history(data, a.artist, lane), rng)
            p["lane"], seed = lane, int(rng.integers(2 ** 31))
            used = [x for b in data["beats"].values() for x in b["params"].get("presets", {}).values()]
            p["presets"] = pick_presets(compose(p, seed), used, rng)
            free = [x for x in NAMES if x not in data["beats"]]
            name = free[int(rng.integers(len(free)))] if free else f"Beat {len(data['beats']) + 1}"
            data["beats"][name] = {"artist": a.artist, "seed": seed, "params": p, "score": None}
            made.append(name)
        learn.save(book, data)
        for k in range(0, len(made), 3):
            jobs = [subprocess.Popen([sys.executable, "-m", "ragebeats", "--dir", str(a.dir), "render", n]) for n in made[k: k + 3]]
            for name, job in zip(made[k: k + 3], jobs):
                p = data["beats"][name]["params"]
                print(f"{name}: {p['lane']}, {p['bpm']} BPM" if job.wait() == 0 else f"{name}: FAILED")


if __name__ == "__main__":
    main()
