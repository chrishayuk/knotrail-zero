"""Recover policy lineage from private graph receipts. No test outcomes."""

import random
from statistics import mean
from branches import arena, decide, muted, finish
from inputs import (
    out,
    lab,
    used,
    reserve,
    arms,
    stages,
    source,
    identity,
    sha,
    read,
    put,
    samples,
    cpu,
)

fork_names = ["second", "promoted", "both", "withdrawn"]


def restore(h, verify=False):
    study = read(out / f"study-{h}.gz")
    entry = source(h)["hist"][-1]
    assert study["entry"] == entry["pin"]
    active = {m: entry["terms"] for m in arms}
    objects = {"entry": entry["terms"]}
    waiting = None
    prior = None
    for j, (r, input_) in enumerate(
        zip(study["rounds"], read(out / f"lesson-{h}.gz"), strict=True)
    ):
        assert r["j"] == j and r["input"] == identity(input_) and r["prior"] == prior
        prior = identity(r)
        g = r["games"]
        if verify:
            assert finish(g["names"], input_["private"], g["rows"]) == g["scores"]
        assert ("waiting" in g["names"]) == (waiting is not None)
        for m in arms:
            key = r["refs"][m]
            candidate = r["proposals"][key]
            assert key == identity(active[m]) == candidate["source"]
            proposed = candidate["trial"]["terms"]
            assert candidate["trial"]["pin"] == candidate["all_trials"][0][-1]
            objects[m + "+" + str(j)] = proposed
            act = r["decisions"][m]
            assert act == decide(j, m, candidate, g["scores"], waiting)
            if act["take"] is not None:
                active[m] = objects[m + "+" + str(act["take"])]
            assert r["after"][m] == identity(active[m])
            objects[m + str(j + 1)] = active[m]
        d = r["decisions"]["defer"]
        waiting = dict(first=d["first"]) if d["offer"] == "suspended" else None
    forks = study["forks"]
    base = study["rounds"][1]["proposals"][identity(entry["terms"])]
    assert base["trial"]["pin"] == forks["base"]
    assert base["digest"] == forks["reuse"]["digest"]
    assert forks["first"] == objects["always+0"]
    both = forks["intact"]["trial"]["terms"]
    assert both == objects["always2"]
    n = len(entry["terms"])
    removed = both[:n] + [t[:-1] + [0] for t in both[n : n + 8]] + both[n + 8 :]
    objects.update(
        dict(
            second=base["trial"]["terms"],
            promoted=forks["reuse"]["trial"]["terms"],
            both=both,
            withdrawn=removed,
        )
    )
    return objects


def roster(items):
    return {m: items[m + "10"] if m in arms else items[m] for m in stages}


def check():
    lock = read(out / "lock.json")
    assert len(lock) == 24 and all(
        sha((out / file).read_bytes()) == digest for file, digest in lock.items()
    )
    seen = used()
    for h in range(12):
        reserve(out / f"lesson-{h}.gz", seen)
    return seen


def rank(h, g):
    table = g["scores"]
    order = random.Random(110000000 + h).sample(arms, len(arms))

    def choice(start, end):
        return sorted(order, key=lambda m: -sum(table[m][start:end]))

    ranked = choice(0, 32)
    top = ranked[0]
    return dict(
        first=top,
        second=ranked[1],
        veto=top if mean(table[top]) > 2 else "entry",
        split=[choice(i, i + 16)[0] for i in (0, 16)],
    )


if __name__ == "__main__":
    seen = check()
    frozen = []
    for h in range(12):
        t = cpu()
        items = restore(h, True)
        rows = samples(False, 32, 109000000 + h, seen)
        g = arena(h, roster(items), rows)
        locked = dict(rows=rows, games=g, ranks=rank(h, g), digest=identity(items))
        put(out / f"rank-{h}.gz", locked)
        frozen.append(identity(locked))
        if not (lab / f"rank-{h}.json").exists():
            put(lab / f"rank-{h}.json", cpu() - t)
        print(h, flush=True)
    put(out / "rank-lock.json", frozen)
