"""python -m ragebeats make slayr -n 4   |   rate "Name" 7 "notes"   |   list"""
import argparse
import os
import subprocess
import sys
from pathlib import Path
import numpy as np
from . import learn
from .recipes import RECIPES
from .songs import compose, plan_journey

NAMES = ("Halo Vandal Mercy Cinder Reaper Vertigo Sable Ratchet Nimbus Fang Mirage Turbo Cobalt Wraith Venom Prism Havoc Zephyr Onyx "
         "Static Ember Glacier Phantom Magnet Saber Voltage Orchid Riot Lynx Dagger Eclipse Quartz Inferno").split()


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
        past, made = learn.history(data, a.artist), []
        deck = list(rng.permutation(recipe["choices"]["signature"]))
        looks = list(rng.permutation(recipe["choices"]["finish"]))
        for k in range(a.n * a.drafts):
            p, seed = learn.next_params(recipe, past, rng), int(rng.integers(2 ** 31))
            p["signature"] = str(deck[k % len(deck)])                             # a different instrument leads each beat
            p["finish"] = str(looks[k % len(looks)])
            p["bpm"] = int(rng.integers(*np.linspace(*recipe["ranges"]["bpm"], 4)[[k % 3, k % 3 + 1]].astype(int)))   # spread tempos out
            earlier = [b["params"]["plan"] for b in data["beats"].values() if "plan" in b["params"]]
            p["plan"] = plan_journey(rng, earlier, learn.taste(recipe, past))
            used = [x for b in data["beats"].values() for x in b["params"].get("presets", {}).values()]
            p["presets"] = pick_presets(compose(p, seed), used, rng)
            free = [x for x in NAMES if x not in data["beats"]]
            name = free[int(rng.integers(len(free)))] if free else f"Beat {len(data['beats']) + 1}"
            data["beats"][name] = {"artist": a.artist, "seed": seed, "params": p, "score": None}
            made.append(name)
        learn.save(book, data)
        ok = []
        for k in range(0, len(made), 3):
            jobs = [subprocess.Popen([sys.executable, "-m", "ragebeats", "--dir", str(a.dir), "render", n]) for n in made[k: k + 3]]
            ok += [n for n, job in zip(made[k: k + 3], jobs) if job.wait() == 0]
        import soundfile as sf
        from .listen import most_different, soundprint
        heard = [b["print"] for n, b in data["beats"].items() if "print" in b]
        prints = [soundprint(sf.read(a.dir / f"{n}.wav")[0]) for n in ok]
        keep = {ok[i]: prints[i] for i in most_different(prints, min(a.n, len(ok)), heard)}
        for n in made:
            if n in keep:
                p = data["beats"][n]["params"]
                data["beats"][n]["print"] = [round(float(v), 3) for v in keep[n]]
                print(f"{n}: {p['bpm']} BPM, {p['finish']}, " + " > ".join(k for k, _ in p["plan"]))
            else:                                       # a draft that sounded too much like the others
                del data["beats"][n]
                (a.dir / f"{n}.wav").unlink(missing_ok=True)
        learn.save(book, data)


if __name__ == "__main__":
    main()
