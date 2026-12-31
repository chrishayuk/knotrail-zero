"""Separate assessments only. Scoped runtime from the nominated native graph."""

from trial import *
from contextlib import nullcontext
from results4 import ci


def evaluate(data):
    def stats(tag):
        x = [points(r[tag]) for r in data]
        return dict(
            openings=ci(map(mean, zip(*x))),
            fits=ci(map(mean, x)),
            individual=[mean(t) for t in x],
            build=ci(x[0]),
        )

    res = {k: stats(k) for k in data[0]}
    delta = []
    gross = []
    for bank in data:
        delta.append([x - y for x, y in zip(points(bank["new"]), points(bank["old"]))])
        gross.append(
            [
                sum(
                    a[1] == 1 and b[1] != 1
                    for a, b in zip(sum(bank[x], []), sum(bank[y], []))
                )
                for x, y in [("new", "old"), ("old", "new")]
            ]
        )
    res["contrast"] = dict(
        paired=ci(map(mean, zip(*delta))), gross=gross, by_fit=ci(map(mean, delta))
    )
    return res


def passed(results, native):
    return (
        results["new"]["openings"][0] > 50
        and results["new"]["build"][0] > 50
        and (
            results["contrast"]["paired"][0] > 0
            if native
            else results["versus"]["openings"][0] > 50
        )
    )


def panel(name, seed):
    extra = read(R / "dev.gz")
    for k in ("hold", "native", "scale"):
        extra += read(R / f"{k}.gz")["roots"]
    for k in ["hold", "screen", "first", "second"]:
        if k == name:
            break
        if k in ["hold", "screen"]:
            assert passed(read(Z2 / f"{k}.json"), k == "screen")
        extra += read(Z2 / f"{k}.gz")["roots"]
    else:
        raise ValueError(name)
    roots = starts(256 if name in ["hold", "screen"] else 512, seed, extra)
    data = []
    if name == "hold":
        ctx = nullcontext(None)
    else:
        from examine import rival

        ctx = rival()
    with ctx as net:
        for h in range(6):
            receipt = read(Z2 / f"pin{h}.gz")
            with player(V / f"player{h}", receipt["pin"]) as (candidate, base1, cold):
                assert cold["manifest"] == digest(receipt["manifest"])
                ref = Forest(cold["models"]["old"])
                old = lambda line, s: choose(ref.scores(line), base1(line, s), 5000)
                foe = (
                    base1
                    if net is None
                    else lambda line, s: max(moves(s), key=net(line).__getitem__)
                )
                tests = {
                    "new": games(roots, candidate, foe),
                    "old": games(roots, old, foe),
                }
                if net is None:
                    tests["versus"] = games(roots, candidate, old)
                data.append(tests)
                print(h, {k: mean(points(g)) for k, g in tests.items()}, flush=True)
    save(Z2 / f"{name}.gz", dict(roots=roots, seed=seed, games=data))
    results = evaluate(data)
    print(results, flush=True)
    save(Z2 / f"{name}.json", results)


if __name__ == "__main__":
    panel(sys.argv[2], int(sys.argv[3]))
