"""Freeze candidate and control policies prior to examination."""

from learn import (
    source,
    prepare,
    pick,
    run,
    triples,
    truth,
    catalogue,
    bits,
    test,
    tests,
    delta,
    out,
    tmp,
    load,
    write,
    digest,
)
from pathlib import Path
import tempfile


def vote(s, x, arm):
    if arm in ("A", "B"):
        return int(arm == "B")
    if arm == "growth":
        override = s["grow"]["override"]
        if override and test(override[0], x):
            return override[1]
        arm = "before"
    return truth(s["arms"][arm])[bits(s, x)]


def grow(s, nom, check):
    def scores(rows):
        return [(r["x"], vote(s, r["x"], "before"), delta(r)) for r in rows]

    def benefit(t, a, rows):
        return sum((a - old) * d for x, old, d in rows if test(t, x))

    bank = scores(nom)
    tries = [(benefit(t, a, bank), t, a) for t in tests(nom) for a in [0, 1]]
    n, t, a = max(tries, key=lambda r: r[0])
    score = benefit(t, a, scores(check)) if n > 0 else None
    return dict(
        offers=len(tries),
        nomination=n,
        check=score,
        override=[t, a] if n > 0 and score > 0 else None,
    )


def unique(s):
    # Conservative static range over all possible feature vectors.
    if s["cue"]:
        ys, zs = [range(2) if t[0] >= 0 else [t[2]] for t in s["branches"]]
    else:
        entries = s["model"]["entries"]
        ys = [int(entries[-1]["rule"]["challenge"])]
        zs = [0] + [
            int(e["rule"]["challenge"])
            for e in entries[:-1]
            if e["accepted"] and e["authority"]["execution"]
        ]
    space = [j for j, (g, y, z) in enumerate(triples) if y in ys and z in zs]
    seen = set()
    ids = []
    for j, t in enumerate([None] + catalogue):
        pattern = tuple(truth(t)[k] for k in space)
        if pattern not in seen and j:
            ids.append(j - 1)
        seen.add(pattern)
    return space, ids


def transfer(g, d, prior, prefix=None, n=6):
    prefix = prefix or g
    specs, episodes = prepare(g, prefix, n)
    receipts = {}
    for arm, policy, count in [
        ("apply", "apply", 1),
        ("order", "order", 1),
        ("first", "fresh", 1),
        ("draw", "random", 1),
        ("all", "fresh", 5),
        ("library", "apply", 5),
    ]:
        receipts[arm] = run(
            d / (g + arm),
            episodes,
            policy,
            count,
            prior if policy in ("order", "apply") else None,
        )
    for j, (s, ep) in enumerate(zip(specs, episodes, strict=True)):
        _, nom, check = load(out / f"{prefix}{s['history']}.gz")["batches"]
        s["arms"] = a = {"before": None}
        s["grow"] = grow(s, nom, check)
        for arm, res in receipts.items():
            a[arm] = res["episodes"][j]["selected"]
        assert a["order"] == a["apply"]
        space, ids = unique(s)
        assert all(bits(s, row["x"]) in space for row in nom + check)
        s["range"] = space
        s["distinct"] = ids
        for k, t in enumerate(catalogue):
            a["fixed" + str(k)] = pick(ep, [k])[0]
            a["raw" + str(k)] = t
        a["two"] = pick(ep, [0, 1])[0]
        a["reinvest"] = pick(ep, ids[:2])[0]
        assert pick(ep, ids)[0] == a["all"]
        print(g, j, receipts["apply"]["episodes"][j]["rank"], a["apply"], a["all"], ids)
    write(
        out / f"{prefix}-transfer.gz",
        dict(specs=specs, receipts=receipts, episodes=episodes),
    )
    return specs


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=tmp) as folder:
        d = Path(folder)
        prior = source(d)
        specs = {g: transfer(g, d, prior) for g in "oc"}
        write(out / "frozen.json", dict(prior=prior["pin"], specs=specs))
        print("sealed", digest(load(out / "frozen.json")))
