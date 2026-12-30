"""Retrospective refit of every directly used certified parent, holding menu seats fixed."""

from lineage import trace
from fit import read, dest, initialise, priorities, section, run, put, sha
from promote import route
from economy import material
from evaluate import parity
from examine import play, prove
from replay import board
from panel import apply, options


def refit(r):
    h, m, i = r["h"], r["arm"], r["index"]
    hist = read(dest / f"r-{h}-{m}.gz")["hist"]
    raw = initialise(
        material(h + 36, "A")[0], route(h, "flat", 0, None), hist[0]["terms"]
    )
    assert sha(raw) == read(dest / f"r-{h}-{m}.gz")["start"]

    def edit(j, history):
        if j == 0:
            return None
        assert hist[1] == history[1]
        plan = route(h, m, j, hist[1])
        return priorities([(a, b, -1 if g == i else g) for a, b, g in plan]) + section(
            b""
        )

    f = f"cuts/{h}-{m}.gz"
    cost = run(raw, edit, f)
    short = read(dest / f)["hist"]
    _, bank = trace(h)
    name = f"{m}.{r['node']}"
    restored = [t[:] for t in short[-1]["terms"]]
    for t in restored:
        assert t[0] >= 4000 or t[3] != i
        if [(t[0] - 1200) // 20, *t[1:3]] in r["slots"]:
            assert t[3] < 0
            t[3:5] = [i, restored[i][0]]
    models = dict(
        off=short[-1]["terms"],
        attached=restored,
        released=bank[name + ".release"],
        intact=bank[m],
    )
    return models, dict(off=short[-1]["digest"], intact=hist[-1]["digest"]), cost


def examine(r, models, refs):
    h, m = r["h"], r["arm"]
    directory = dest / "cuts" / m
    directory.mkdir(exist_ok=True)
    origins = read(dest / f"r/o-{h}.gz")
    put(directory / "end.json.gz", read(dest / "r/end.json.gz"))
    costs = dict(
        check=parity("r", h, models, refs),
        proof=prove(h, models, directory),
        play=play(h, models, directory, origins, list(models), 68110001 + 128 * h),
    )
    paths = read(directory / f"games-{h}.gz")
    original = read(dest / f"r/games-{h}.gz")
    archived = read(dest / f"r/links-{h}.gz")
    proofs = read(directory / f"proof-{h}.gz")
    result = {}
    for j, k in enumerate(paths["names"]):
        guaranteed = []
        for n, (_, z) in enumerate(proofs["rows"]):
            if k in ("intact", "released"):
                assert (
                    z[2 * j : 2 * j + 2]
                    == archived[m if k == "intact" else f"{m}.{r['node']}.release"][n]
                )
            if z[2 * j + 1] == 1:
                guaranteed.append(n)
        margins = []
        for n, row in enumerate(paths["rows"]):
            b, c = board(origins[n // 2])
            b = list(b)
            assert c == "B"
            if k == "intact":
                assert row[j] == original["rows"][n][original["names"].index(m)]
            for t, a in enumerate(bytes.fromhex(row[j])):
                apply(b, "BW"[t % 2], a)
            assert not options(b, "B") and not options(b, "W")
            margins.append((b.count("B") - b.count("W")) * (-1) ** (n % 2))
        assert len(margins) == 128
        result[k] = dict(wins=guaranteed, margins=margins)
        print(
            h,
            m,
            k,
            len(guaranteed),
            sum(1 + (s > 0) - (s < 0) for s in margins) / 2,
            [
                z[1][2 * j + 1]
                for n, z in enumerate(proofs["rows"])
                if n in (22, 153, 296, 307)
            ],
            flush=True,
        )
    put(directory / f"results-{h}.gz", result)
    return costs


if __name__ == "__main__":
    (dest / "cuts").mkdir(exist_ok=True)
    selected = [r for r in read(dest / "r/lineage.gz") if r["children"]]
    assert len(selected) == 4
    fitted = [refit(r) for r in selected]
    put(
        dest / "cuts/lock.json",
        {p.name: sha(p.read_bytes()) for p in (dest / "cuts").glob("*.gz")},
    )
    timings = []
    for r, (models, refs, cost) in zip(selected, fitted, strict=True):
        timings.append(dict(fit=cost, assessment=examine(r, models, refs)))
    if not (dest / "cuts/usage.json").exists():
        put(dest / "cuts/usage.json", timings)
