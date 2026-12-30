"""Summaries use opening pairs and individual roots as their conditional units."""

from statistics import mean, stdev
from math import sqrt
from collections import Counter, defaultdict
from xii import out, read, put


def ci(v):
    a = mean(v)
    t = {
        11: 2.228139,
        4096: 1.960544,
        1024: 1.962284,
        256: 1.96931,
        8192: 1.960254,
        2048: 1.961124,
    }[len(v)]
    d = t * stdev(v) / sqrt(len(v))
    return [round(z, 6) for z in (a, a - d, a + d)]


def bounds(r):
    losses = r["lost"]
    return [
        r["net"][0] > 0
        and r["score"][1] > 50
        and 1000 * len(losses) <= r["initial"] * t
        for t in (0, 1, 5, 10)
    ]


def summarize(data):
    results = {}
    roots = data["roots"]
    base = {i for i, r in enumerate(roots) if r[1][2]}
    full = {i for i, r in enumerate(roots) if r[2][2]}
    for i, name in enumerate(data["names"]):
        wins = {j for j, r in enumerate(roots) if r[i + 1][2]}
        r = dict(
            initial=len(base),
            added=sorted(wins - base),
            lost=sorted(base - wins),
            saved=sorted((base - full) & wins),
            sacrificed=sorted((full - base) - wins),
            agreement=sum(t[i + 1][0] == t[2][0] for t in roots),
            accuracy=100 * mean(t[i + 1][1] == t[0] for t in roots),
            net=ci([100 * (t[i + 1][2] - t[1][2]) for t in roots]),
            score=ci([25 * t[i] for t in data["games"]]),
            vs_half=ci([25 * (t[i] - t[3]) for t in data["games"]]),
            vs_full=ci([25 * (t[i] - t[1]) for t in data["games"]]),
        )
        r["budgets"] = bounds(r)
        r["stronger"] = (
            r["budgets"][2]
            and len(r["lost"]) < len(base - full)
            and r["vs_half"][1] > 0
        )
        if "challenge" in data:
            ch = data["challenge"]
            r.update(
                challenge=dict(
                    optimal=sum(t[i + 1][1] == t[0] for t in ch),
                    better=sum(t[i + 1][1] > t[1][1] for t in ch),
                    worse=sum(t[i + 1][1] < t[1][1] for t in ch),
                    active=sum(t[i + 1][0] == t[2][0] for t in ch),
                    intermediate=sum(t[i + 1][0] not in (t[1][0], t[2][0]) for t in ch),
                )
            )
        results[name] = r
    return results


def conflicts(g, data):
    r = read(out / f"{g}-challenge.gz")
    d = data["challenge"]
    out0 = {}
    for p in [0, 3, 8, 15]:
        groups = defaultdict(Counter)
        for a, b in zip(r, d, strict=True):
            x = tuple(round(v, 7) for v in a[-2][:p])
            z = b[2][1] - b[1][1]
            if z:
                groups[x][z > 0] += 1
        out0[str(p)] = dict(
            groups=len(groups),
            repeated=sum(sum(v.values()) > 1 for v in groups.values()),
            opposites=sum(len(v) == 2 for v in groups.values()),
            errors=sum(min(v[False], v[True]) for v in groups.values()),
        )
    return out0


def main():
    for g in ("o", "c"):
        data = read(out / f"{g}-11-exam.gz")
        z = summarize(data)
        put(out / f"{g}-summary.json", z)
        col = conflicts(g, data)
        put(out / f"{g}-collisions.json", col)
        print(g, z["off"]["initial"], col, flush=True)
        for name, r in list(z.items())[:9]:
            print(
                name,
                len(r["added"]),
                len(r["lost"]),
                r["score"],
                r["vs_half"],
                r["budgets"],
                list(r["challenge"].values()),
            )
    transfer = [summarize(read(out / f"o-{i}-exam.gz")) for i in range(11)]
    put(out / "transfer.gz", transfer)
    for m in transfer[0]:
        values = [z[m] for z in transfer]
        print(
            "other",
            m,
            ci([r["score"][0] for r in values]),
            sum(len(r["added"]) for r in values),
            sum(len(r["lost"]) for r in values),
            sum(r["budgets"][2] for r in values),
        )


if __name__ == "__main__":
    main()
