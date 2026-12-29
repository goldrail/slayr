"""Says in plain words what the AI decided for one beat: python -m ragebeats explain "Riot 2"."""
from .songs import compose

NOTES = "C C# D D# E F F# G G# A A# B".split()
SAY = {"drive": "how hard the 808 is distorted", "tail": "how long it rings", "low": "how loud it sits"}


def third(value, lo, hi):
    return ("low", "middle", "high")[min(2, int(3 * (value - lo) / (hi - lo + 1e-9)))]


def explain(name, entry, recipe):
    p = entry["params"]
    beat = compose(p, entry["seed"])
    loop = next(iter(beat.loops.values()))
    roots = [NOTES[loop.note(d) % 12] for *_, d in loop.chords]
    out = [f"{name}: {entry['artist']}, {p['bpm']} BPM, kind \"{p['concept']}\"", "", f"Chords move through: {' '.join(roots)}"]
    if loop.lead:
        out.append("Melody it kept: " + " ".join(NOTES[m % 12] for _, _, m in loop.lead))
    r = recipe["ranges"]
    out.append("808: " + ", ".join(f"{SAY[k]} is {third(p[f'bass_{q}'], *r[f'bass_{q}'])}" for k, q in (("drive", "drive"), ("tail", "tail"), ("low", "level"))))
    out += ["", "Song:"]
    t, bar = 0.0, 240 / beat.bpm
    for s in beat.sections:
        first, second = s["halves"]
        joins = [x for x in second if x not in first]
        line = f"  {int(t // 60)}:{int(t % 60):02}  {s['name']:10} {', '.join(first)}" + (f", then adds {', '.join(joins)}" if joins else "")
        line += f" | 808: {s['bass'] or 'none'} | drums: {s['drums'][0] or 'none'}" + (f" then {s['drums'][1]}" if s["drums"][1] != s["drums"][0] else "")
        out.append(line)
        t += s["bars"] * bar
    if entry.get("score") is not None:
        out += ["", f"Score: {entry['score']} out of 10"]
    return "\n".join(out)
