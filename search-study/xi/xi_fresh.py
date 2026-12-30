"""Out-of-panel evaluation of locked hindsight choices."""

import tempfile
from statistics import mean
from lattice import (
    exclude,
    reserve,
    rep,
    old,
    out,
    work,
    read,
    put,
    cpu,
    key,
    samples,
    offer,
    panel,
    execute,
    frozen,
    modes,
    sha,
)
from xi_frontier import measures, byhistory


def prior():
    seen = exclude()
    for i in range(12):
        reserve(rep / f"input-{i}.gz", seen)
    for f in [
        *rep.glob("duel-*.gz"),
        rep / "end.json.gz",
        old / "exception/direct.gz",
        old / "exception/end.json.gz",
    ]:
        for _, a, b in read(f):
            seen.add(key(a, b))
    return seen


def populate(folder, offset, seen):
    put(folder / "end.json.gz", samples(True, 1024, 131000000 + offset, seen))
    for h in range(12):
        put(
            folder / f"direct-{h}.gz", samples(False, 128, 132000000 + offset + h, seen)
        )


def run():
    locked = read(out / "picks.json")
    seen = prior()
    populate(out, 0, seen)
    roots = read(out / "end.json.gz")
    for h in range(12):
        t = cpu()
        rows = []
        starts = read(out / f"direct-{h}.gz")
        for r in read(out / f"lattice-{h}.gz"):
            j = r["j"]
            terms, b, _, _ = offer(h, j)
            assert b == r["block"]
            weights = []
            names = []
            for k, ws in zip(modes, [frozen(b), r["weights"]]):
                for name, m in locked[h * 10 + j][k].items():
                    names.append(k + "-" + name)
                    weights.append(ws[m])
            assert not any(weights[0])
            with tempfile.TemporaryDirectory(dir=work) as d:
                f = panel(h, terms, b, d)
                wins = execute(f, b, weights, roots, "wins")
                pairs = execute(f, b, weights, starts, "duels")
            n, g, l, p = measures(wins, pairs)
            rows.append(
                dict(
                    h=h,
                    j=j,
                    n=n,
                    names=names,
                    wins=wins,
                    pairs=pairs,
                    metrics=dict(zip(names, zip(g, l, p))),
                )
            )
        put(out / f"fresh-{h}.gz", rows)
        cost = cpu() - t
        print(h, round(cost, 3), flush=True)
        if not (out / f"cost-{h}.json").exists():
            put(out / f"cost-{h}.json", cost)


def report():
    data = [r for h in range(12) for r in read(out / f"fresh-{h}.gz")]
    before = read(out / "frontier.gz")
    summary = {}
    for name in data[0]["names"]:
        k, s = name.split("-")

        def ab(r):
            x, y, z = r["metrics"][name]
            return x, y, 25 * z / 128

        def good(r):
            g, l, p = ab(r)
            return g > 0 and not l

        def selected(b):
            g, l, *_ = b[k]["metrics"][s]
            return g > 0 and not l

        active = [r for r, b in zip(data, before) if selected(b)]
        summary[name] = dict(
            success=sum(map(good, data)),
            conditional=[sum(map(good, active)), len(active)],
            joint=sum(good(r) and ab(r)[2] > 50 for r in data),
            damaged=sum(ab(r)[1] > 0 for r in data),
            acquired=sum(ab(r)[0] for r in data),
            lost=sum(ab(r)[1] for r in data),
            net=byhistory(data, lambda r: ab(r)[0] - ab(r)[1]),
            strength=byhistory(data, lambda r: ab(r)[2]),
            conditional_strength=mean(ab(r)[2] for r in active) if active else None,
            vs_full=byhistory(
                data,
                lambda r: 100
                * (
                    int(good(r))
                    - int(
                        r["metrics"]["frozen-full"][0] > 0
                        and not r["metrics"]["frozen-full"][1]
                    )
                ),
            ),
            rate=byhistory(data, lambda r: 100 * int(good(r))),
        )
        print(name, summary[name])
    put(out / "confirmation.json", summary)


if __name__ == "__main__":
    run()
    report()
