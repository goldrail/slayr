"""python -m ragebeats make slayr -n 4   |   rate "Name" 7 "notes"   |   explain "Name"   |   list"""
import argparse
import os
import subprocess
import sys
from pathlib import Path
import numpy as np
from . import learn
from .recipes import RECIPES, concepts, recipe_for
from .songs import compose

NAMES = ("Halo Vandal Mercy Cinder Reaper Vertigo Sable Ratchet Nimbus Fang Mirage Turbo Cobalt Wraith Venom Prism Havoc Zephyr Onyx "
         "Static Ember Glacier Phantom Magnet Saber Voltage Orchid Riot Lynx Dagger Eclipse Quartz Inferno Comet Shiver Rogue Tempest Hex Blitz Nova Marrow Talon Sleet "
         "Bruiser Gasoline Rust Chainsaw Molotov Wasp Payphone Bleach Concrete Fever Razor Hollow Trigger Smoke Diesel Brick Sirens Teeth Copper").split()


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
    m.add_argument("--drafts", type=int, default=2, help="beats rendered for every one kept")
    m.add_argument("--concept", help="make only this kind, such as guitar or club")
    r = sub.add_parser("rate")
    r.add_argument("name")
    r.add_argument("score", type=float)
    r.add_argument("notes", nargs="?", default="")
    sub.add_parser("list")
    one = sub.add_parser("render")
    one.add_argument("name")
    why = sub.add_parser("explain", help="show every decision behind a beat")
    why.add_argument("name")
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
    elif a.cmd == "explain":
        from .explain import explain
        if a.name not in data["beats"] or data["beats"][a.name].get("engine") != learn.ENGINE:
            raise SystemExit("Need the name of a beat made with the current version. See `list`.")
        entry = data["beats"][a.name]
        print(explain(a.name, entry, recipe_for(entry["artist"], entry["params"]["concept"])))
    elif a.cmd == "render":
        render_file(data["beats"][a.name], a.dir / f"{a.name}.wav")
    else:
        from .mixdown import pick_presets
        rng = np.random.default_rng(a.seed)
        past, made = learn.history(data, a.artist), []
        order = [str(x) for x in rng.permutation(concepts(a.artist))]
        for k in range(a.n * a.drafts):
            kind = a.concept or order[k % len(order)]
            recipe = recipe_for(a.artist, kind)
            mine = [x for x in past if x[0]["concept"] == kind] if "concepts" in RECIPES[a.artist] else past
            p, seed = learn.next_params(recipe, mine, rng), int(rng.integers(2 ** 31))
            p["concept"] = kind              # neighbours never share a concept, or a tempo
            if "pattern" in recipe["choices"]:                             # every beat in a batch gets its own 808 rhythm
                p["pattern"] = (p["pattern"] if k == 0 else data["beats"][made[-1]]["params"]["pattern"] + 1) % len(recipe["choices"]["pattern"])
            lo, hi = recipe["ranges"]["bpm"]
            if "concepts" not in RECIPES[a.artist]:
                p["bpm"] = round(lo + (hi - lo) * ((k * 2) % len(order) + rng.random()) / len(order))
            used = [x for b in data["beats"].values() for x in b["params"].get("presets", {}).values()]
            p["presets"] = pick_presets(compose(p, seed), used, rng)
            free = [x for x in NAMES if x not in data["beats"]]
            name = free[int(rng.integers(len(free)))] if free else f"Beat {len(data['beats']) + 1}"
            data["beats"][name] = {"artist": a.artist, "seed": seed, "params": p, "score": None, "engine": learn.ENGINE}
            made.append(name)
        learn.save(book, data)
        ok, start = [], lambda n: subprocess.Popen([sys.executable, "-m", "ragebeats", "--dir", str(a.dir), "render", n])
        for k in range(0, len(made), 3):
            jobs = {n: start(n) for n in made[k: k + 3]}
            for n, job in jobs.items():
                if job.wait() == 0 or start(n).wait() == 0:      # the synth plugin sometimes crashes, so try twice
                    ok.append(n)
                else:
                    print(f"{n} failed to render twice and was dropped", file=sys.stderr)
        import soundfile as sf
        from .listen import most_different, soundprint
        heard = [b["print"] for n, b in data["beats"].items() if "print" in b]
        prints = [soundprint(sf.read(a.dir / f"{n}.wav")[0]) for n in ok]
        keep = {ok[i]: prints[i] for i in most_different(prints, min(a.n, len(ok)), heard)}
        for n in made:
            if n in keep:
                p = data["beats"][n]["params"]
                data["beats"][n]["print"] = [round(float(v), 3) for v in keep[n]]
                print(f"{n}: {p['bpm']} BPM, {p['concept']}")
            else:                                       # a draft that sounded too much like the others
                del data["beats"][n]
                (a.dir / f"{n}.wav").unlink(missing_ok=True)
        learn.save(book, data)


if __name__ == "__main__":
    main()
