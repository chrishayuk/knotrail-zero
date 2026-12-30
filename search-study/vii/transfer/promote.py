"""Reopen earlier non-winning coordinates with alternative parent rules."""

import random
from fit import read, dest, initialise, priorities, run, collect, section, cpu
from screen_parents import source, basis
from economy import material

methods = "ordinary flat random frequency immediate diversity future descendant temporary triggered".split()


def route(h, m, stage, first):
    ranks = read(dest / f"order{h}.json")
    initial = ranks["initial"]
    if not stage:
        return [(a, b, -1) for a, b in initial]
    prior = {tuple(t[:2]) for t in first["offer"]}
    rng = random.Random(68300001 + h)
    eligible = [tuple(z) for z in initial if tuple(z) not in prior]
    revived = rng.sample(eligible, 16)
    fresh = random.Random(68301001 + 10 * h + stage)
    if m == "ordinary":
        return [(a, b, -1) for a, b in fresh.sample(basis, 32)]
    extra = fresh.sample([pair for pair in basis if pair not in revived], 16)
    if m == "flat":
        parents = [-1] * 16
    elif m == "triggered":
        pool = {}
        if first["selected"] != 99:
            for i, row in enumerate(first["terms"]):
                if row[0] < 4000:
                    pool.setdefault(tuple(row[1:4]), i)
        pool = list(pool.values()) or [-1]
        parents = [pool[i % len(pool)] for i in range(16)]
    else:
        offset = 16 if m == "temporary" and stage == 2 else 0
        parents = [ranks["pool"][j] for j in ranks["orders"][m][offset : offset + 16]]
    return [(a, b, g) for (a, b), g in zip(revived, parents, strict=True)] + [
        (a, b, -1) for a, b in extra
    ]


def fit(h):
    start = cpu()
    old = [t[:5] + [0] for t in source(h)]
    raw = initialise(material(h + 36, "A")[0], route(h, "flat", 0, None), old)
    metadata = {"assembly": cpu() - start}
    for m in methods:

        def update(j, hist):
            if not j:
                return None
            plan = route(h, m, j, hist[1])
            return priorities(plan) + section(b"")

        f = f"r-{h}-{m}.gz"
        metadata[m] = run(raw, update, f)
        hist = read(dest / f)["hist"]
        for j, row in enumerate(hist[1:]):
            applied = {(a, b): g for a, b, g in route(h, m, j, hist[1])}
            assert all(applied.get((a, b), -1) == g for a, b, g, _ in row["offer"])
        assert hist[1] == read(dest / f"r-{h}-ordinary.gz")["hist"][1]
    return metadata


if __name__ == "__main__":
    collect("r", 12, fit)
