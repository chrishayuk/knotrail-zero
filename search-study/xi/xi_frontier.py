"""Historical attainable choices. No model trained or deployed here."""

from lattice import out, read, put, sha, decode, effective, frozen, modes, interval
from statistics import mean

bits = [1 << i for i in range(8)]
sizes = [i.bit_count() for i in range(256)]


def measures(w, p):
    roots = list(map(decode, w))
    return (
        roots[0].bit_count(),
        [(n & ~roots[0]).bit_count() for n in roots],
        [(roots[0] & ~n).bit_count() for n in roots],
        [sum(map(int, x)) for x in p],
    )


def analyse(r, i):
    q = slice(i * 256, (i + 1) * 256)
    n, g, l, p = measures(r["wins"][q], r["pairs"][q])
    assert p[0] == 64
    weights = r["weights"] if i else frozen(r["block"])
    eff = [effective(r["block"], w) for w in weights]
    slots = [sum(v != 0 for v in w) for w in eff]
    a = range(256)
    zero = [m for m in a if not l[m] and g[m]]

    def gain(m):
        return g[m], p[m], -sizes[m], -m

    def comp(m):
        return p[m], -l[m], g[m], -sizes[m], -m

    def minimal(m):
        return -sizes[m], g[m], p[m], -m

    def best(z, k):
        return max(z, key=k, default=0)

    menu = dict(
        empty=0,
        full=255,
        maximum=best(zero, gain),
        minimal=best(zero, minimal),
        single=best([m for m in zero if sizes[m] == 1], gain),
    )
    limits = (100, 99, 95, 0)
    for t in limits:
        menu["score" + str(t)] = best(
            [m for m in a if 100 * l[m] <= (100 - t) * n], comp
        )
    trade = []
    for limit in sorted(set(l)):
        pool = [m for m in a if l[m] <= limit]
        trade.append(
            [
                limit,
                [
                    [
                        best([m for m in pool if sizes[m] <= s], k)
                        for k in (lambda m: (g[m], -l[m], p[m], -sizes[m], -m), comp)
                    ]
                    for s in range(9)
                ],
            ]
        )
    net = [x - y for x, y in zip(g, l)]
    wins = list(map(decode, r["wins"][q]))
    atoms = []
    for b in bits:
        rest = 255 - b
        contexts = [m for m in a if not b & m]
        atoms.append(
            dict(
                bit=b,
                gain=g[b],
                loss=l[b],
                points=p[b],
                net_in_full=net[255] - net[rest],
                helpful=sum(net[m + b] > net[m] for m in contexts),
                harmful=sum(net[m + b] < net[m] for m in contexts),
                dispensable=(wins[rest] | wins[255]) == wins[rest]
                and wins[rest] != wins[255],
                dominates=(wins[rest] | wins[255]) == wins[rest]
                and wins[rest] != wins[255]
                and p[rest] >= p[255],
            )
        )
    return dict(
        n=n,
        menu=menu,
        atoms=atoms,
        trade=trade,
        distinct=len(set(eff)),
        minloss=min([l[m] for m in a if g[m]], default=None),
        min_effective=min((slots[m] for m in zero), default=None),
        min_joint=min((sizes[m] for m in zero if p[m] > 64), default=None),
        min_score_size={
            str(t): min(
                sizes[m]
                for m in a
                if p[m] == p[menu["score" + str(t)]] and 100 * l[m] <= (100 - t) * n
            )
            for t in limits
        },
        metrics={k: [g[m], l[m], p[m], sizes[m], slots[m]] for k, m in menu.items()},
    )


def byhistory(rows, fn):
    return interval(
        [mean(fn(r) for r in rows[10 * h : 10 * h + 10]) for h in range(12)]
    )


def main():
    data = []
    for h in range(12):
        f = out / f"lattice-{h}.gz"
        assert sha(f.read_bytes()) == read(out / "lattice-lock.json")[f.name]
        for r in read(f):
            data.append(
                dict(
                    h=h,
                    j=r["j"],
                    accepted=r["accepted"],
                    coords=len(set(tuple(t[1:4]) for t in r["block"])),
                    diffwins=sum(x != y for x, y in zip(r["wins"], r["wins"][256:])),
                    diffpairs=sum(x != y for x, y in zip(r["pairs"], r["pairs"][256:])),
                    **{k: analyse(r, i) for i, k in enumerate(modes)},
                )
            )
    assert len(data) == 120 and sum(r["accepted"] for r in data) == 75
    put(out / "frontier.gz", data)
    put(out / "picks.json", [{k: r[k]["menu"] for k in modes} for r in data])
    print(
        "repeats",
        sum(r["coords"] < 8 for r in data),
        "different",
        *[sum(r[k] for r in data) for k in ("diffwins", "diffpairs")],
    )
    for k in modes:
        rows = [r[k] for r in data]

        def ok(r, s):
            g, l, *_ = r["metrics"][s]
            return g > 0 and not l

        print(
            k,
            "primary pp",
            byhistory(
                rows, lambda r: 100 * (int(ok(r, "maximum")) - int(ok(r, "full")))
            ),
        )
        for s in rows[0]["menu"]:
            print(
                s,
                *[
                    sum(
                        ok(r, s) and (not test or not d["accepted"])
                        for r, d in zip(rows, data)
                    )
                    for test in (False, True)
                ],
                *[round(mean(x), 3) for x in zip(*(r["metrics"][s] for r in rows))],
            )
        atoms = [a for r in rows for a in r["atoms"]]
        print(
            "joint",
            sum(r["min_joint"] is not None for r in rows),
            "joint single",
            sum(r["min_joint"] == 1 for r in rows),
        )
        print(
            "atomic gain,loss,net negative,helps somewhere,helps full,dominated,strict sub",
            *[
                sum(fn(a) for a in atoms)
                for fn in (
                    lambda a: a["gain"] > 0 and not a["loss"],
                    lambda a: a["loss"] > 0,
                    lambda a: a["loss"] > a["gain"],
                    lambda a: a["loss"] > a["gain"] and a["helpful"] > 0,
                    lambda a: a["loss"] > a["gain"] and a["net_in_full"] > 0,
                    lambda a: a["dominates"],
                    lambda a: a["dispensable"],
                )
            ],
        )


if __name__ == "__main__":
    main()
