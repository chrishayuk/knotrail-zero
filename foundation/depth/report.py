"""Portable, stdlib only. Run on the archived evidence with no learned runtime."""

from pathlib import Path
from statistics import mean, stdev
import math, json, gzip, sys

out = Path(__file__).resolve().parent / "results"


def load(p):
    return json.loads(
        gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    )


def ci(v):
    n = len(v)
    if n == 1:
        return [v[0]]
    m = mean(v)
    w = (
        stdev(v)
        * {3: 4.303, 6: 2.571, 64: 1.999, 128: 1.979, 256: 1.970, 512: 1.965}[n]
        / math.sqrt(n)
    )
    return [round(x, 4) for x in (m, m - w, m + w)]


def blocks(g, k):
    paths = load(out / f"{g}-{'replication' if k=='repeat' else 'exam'}.json")[k]
    for j in range(0, len(paths), 32):
        rows = load(out / f"{g}-{k}-{j}.gz")
        assert paths[j : j + 32] == [r["root"] for r in rows]
        yield rows


def gather(g, k):
    a = load(out / f"{g}-{k}.json")
    trees = k in ("six", "eight")
    data = [r["data"] for b in blocks(g, k) for r in b]
    return {
        arm: [
            [[r[h[arm]][1]] if trees else [s[h[arm]][1] for s in r] for r in data]
            for h in a
        ]
        for arm in a[0]
    }


def calculate(g, k):
    x = gather(g, k)
    tree = k in ("six", "eight")

    def points(v):
        return 100 * v[0] if tree else 50 + 25 * sum(v)

    def contrast(a, b, offset=0):
        pairs = [
            [(p, q) for p, q in zip(r, s, strict=True)]
            for r, s in zip(x[a][offset:], x[b][offset:], strict=True)
        ]
        d = [[points(p) - points(q) for p, q in group] for group in pairs]
        roots = list(map(mean, zip(*d)))
        fits = list(map(mean, d))
        split = len(roots) // 2
        changes = [
            (i, j)
            for group in pairs
            for p, q in group
            for i, j in zip(p, q, strict=True)
        ]
        return dict(
            roots=ci(roots),
            fits=ci(fits),
            byFit=fits,
            panels=[mean(roots[:split]), mean(roots[split:])] if split else [],
            winsGained=sum(i == 1 and j != 1 for i, j in changes),
            winsLost=sum(i != 1 and j == 1 for i, j in changes),
            retained=sum(i == j == 1 for i, j in changes),
            improved=sum(i > j for i, j in changes),
            worse=sum(i < j for i, j in changes),
        )

    result = {}
    for a, v in x.items():
        rows = [[points(z) for z in row] for row in v]
        outcomes = [i for row in v for z in row for i in z]
        result[a] = dict(
            score=ci(list(map(mean, zip(*rows)))),
            values=list(map(mean, rows)),
            wdl=[outcomes.count(i) for i in [1, 0, -1]],
            vsA=contrast(a, "A"),
            vs6=contrast(a, "6"),
        )
    full = "60" if g == "o" else "42"
    for name in ["16", full]:
        for b in ["mixed", "scratch", "withdraw", "random", "product", "forced"]:
            if b + name in x:
                result[name]["vs" + b] = contrast(name, b + name)
    for a in ("investment", "mixed16", "16"):
        if a in x:
            result[a]["last3"] = contrast(a, "6", 3)
    return result


def costs(g):
    f = load(out / f"{g}-freeze.gz")
    ledger = sorted(
        f["ledger"], key=lambda r: (r["h"], r["limit"], r["arm"] == "independent")
    )
    times = [json.loads(s) for s in (out / f"{g}-cpu.jsonl").read_text().splitlines()]
    assert len(times) == len(ledger) == len(set(tuple(t[:3]) for t in times))
    for r, (h, i, a, cpu, fit, rss) in zip(ledger, times, strict=True):
        assert (
            h,
            a,
            (
                [2, 4, 6, 8, 10, 12, 16, 32, 60 if g == "o" else 42][i]
                if g == "o" or i < 7
                else 42
            ),
        ) == (r["h"], r["arm"], r["limit"])
        r.update(cpu=cpu + fit, fit=fit, rss=rss)

    def bill(rows):
        return {
            **{k: sum(r[k] for r in rows) for k in ("lines", "plies", "cpu", "fit")},
            "active": sum(r["gain"] > 0 for r in rows),
            "attempts": len(rows),
        }

    result = {
        "peak": max(r["rss"] for r in ledger),
        "selection": bill([r for r in ledger if r["h"] < 3]),
        "choice": f["best"],
    }
    for a in ["inherit", "independent"]:
        for n in (16, 60 if g == "o" else 42):
            result[a + str(n)] = bill(
                [r for r in ledger if r["arm"] == a and r["limit"] <= n]
            )
    return result


if __name__ == "__main__":
    g = sys.argv[1]
    kinds = sys.argv[2:] or (
        ["home", "six", "absolute", "repeat"]
        + (["eight", "uct", "edax", "azg"] if g == "o" else [])
    )
    result = dict(costs=costs(g))
    for k in kinds:
        d = calculate(g, k)
        result[k] = d
        print(
            g,
            k,
            " ".join(
                f"{n}={z['score'][0]:.3f}"
                for n, z in d.items()
                if n.isnumeric() or n in ["A", "mixed16", "scratch16", "investment"]
            ),
        )
        print("16 vs 6", d["16"]["vs6"]["roots"], d["16"]["vs6"]["fits"])
    if len(sys.argv) == 2:
        text = json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n"
        path = out / f"{g}-summary.json"
        if path.exists():
            assert path.read_text() == text
        else:
            path.write_text(text)
