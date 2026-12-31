"""New training seeds through the original Learn consumer, isolated graph repositories."""

from generate import (
    lab,
    out,
    prepare,
    digest,
    models,
    load,
    write,
    query,
    stage,
    fresh,
    Random,
)
from permission_scores import summary, stats, paired, games
from base import adapter
import direct_fit


def new_programs():
    fits = load(out / "new.gz")
    assert load(out / "new-seal.json") == {k: digest(v) for k, v in fits.items()}
    programs = [fits[str(h)]["model"]["entries"] for h in range(12, 18)]
    old, refs = models()
    return [[], *programs, old[refs[11][-1]]]


def scores(rows):
    result = {
        name: summary(rows, [[i, c] for i in range(1, 7)])
        for name, c in [("once", 1), ("three", 3), ("repeat", "repeat")]
    }
    result["frozen11"] = summary(rows, [[7, "repeat"]])
    by_fit = []
    for i in range(1, 7):
        r, o = [paired(games(rows, [i, c])) for c in ("repeat", 1)]
        by_fit.append([a - b for a, b in zip(r, o)])
    result["repeat_minus_once"] = stats([sum(v) / 6 for v in zip(*by_fit)])
    return result


if __name__ == "__main__":
    seen = prepare()
    home = lab / "new"
    home.mkdir(exist_ok=True)
    direct_fit.lab = adapter.lab = adapter.learners.lab = home
    direct_fit.dest = out
    direct_fit.acquire(seen, 12, "new")
    programs = new_programs()
    binary = lab / "seeds/branches"
    stage((programs, [0, 12, 13, 14, 15, 16, 17, 11]), binary, "new-pin.json")
    parts = []
    for k in [7, 8]:
        rng = Random(7410300 + k)
        panel = []
        for i in range(128):
            root = bytes(fresh(rng, seen, 8 + 8 * (i % 2))[0]).hex()
            panel.append([root, query(root, range(8), binary=binary)])
        write(out / f"seed{k}.gz", panel)
        parts.append(panel)
    report = [scores(r) for r in [*parts, parts[0] + parts[1]]]
    write(out / "training.json", report)
    print("new fits", report[-1]["repeat"])
