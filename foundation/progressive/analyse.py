"""Read-only analysis of recorded paired paths. No runtime dependencies."""

from pathlib import Path
from statistics import mean, stdev
from math import sqrt
from itertools import combinations
from functools import lru_cache
import gzip, json, sys

root = Path(__file__).resolve().parent / "results"


def get(n):
    p = root / n
    return json.loads(
        gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    )


def put(n, v):
    p = root / n
    if p.exists():
        assert get(n) == v
    else:
        p.write_text(json.dumps(v, separators=(",", ":"), sort_keys=True) + "\n")


def ci(x):
    n = len(x)
    m = mean(x)
    w = stdev(x) * {6: 2.571, 128: 1.979, 256: 1.970, 512: 1.965}[n] / sqrt(n)
    return [round(u, 5) for u in (m, m - w, m + w)]


def effect(d):
    hist = list(map(mean, d))
    origins = list(map(mean, zip(*d, strict=True)))
    return dict(openings=ci(origins), fits=ci(hist), each=hist, canonical=ci(d[0]))


def paired(x, y):
    vals = [
        [(sum(p) - sum(q)) * 25 for p, q in zip(a, b, strict=True)]
        for a, b in zip(x, y, strict=True)
    ]
    changes = [
        (i, j)
        for a, b in zip(x, y, strict=True)
        for p, q in zip(a, b, strict=True)
        for i, j in zip(p, q, strict=True)
    ]
    return {
        **effect(vals),
        "gains": sum(i == 1 and j != 1 for i, j in changes),
        "losses": sum(i != 1 and j == 1 for i, j in changes),
        "retained": sum(i == j == 1 for i, j in changes),
        "improved": sum(i > j for i, j in changes),
        "damaged": sum(i < j for i, j in changes),
    }


def rows(k):
    p = get("exam.gz")[k]
    for offset in range(0, len(p), 16):
        records = get(f"{k}-{offset}.gz")
        assert [r["root"] for r in records] == p[offset : offset + 16]
        yield from records


def extract(k):
    a = get(k + ".json")
    games = list(rows(k))

    def matrix(arm, part, field):
        return [
            [
                [
                    seat[part][str(idx[arm]) if part == "handoff" else idx[arm]][field]
                    for seat in r["seats"]
                ]
                for r in games
            ]
            for idx in a
        ]

    raw = {v: matrix(v, "games", 1) for v in a[0]}
    changed = {v: matrix(v, "games", 2) for v in a[0]}
    if "head" in games[0]["seats"][0]:
        raw["head"] = [
            [[seat["head"][h][1] for seat in r["seats"]] for r in games]
            for h in range(6)
        ]
        for arm in [
            "rc",
            "learned",
            "context",
            "512",
            "solo0",
            "solo1",
            "solo2",
            "solo3",
        ]:
            raw["revert" + arm] = matrix(arm, "handoff", 1)
            changed["revert" + arm] = matrix(arm, "handoff", 3)
        assert raw["revertrc"] == raw["A"]
    return raw, changed


def flat(z):
    return [n for row in z for pair in row for n in pair]


def panel(k):
    x, count = extract(k)
    d = {}
    for arm, m in x.items():
        vals = flat(m)
        r = effect([[50 + 25 * sum(p) for p in row] for row in m])
        r["wdl"] = [vals.count(i) for i in [1, 0, -1]]
        if arm in count:
            r["preEnd" if arm.startswith("revert") else "changes"] = sum(
                flat(count[arm])
            )
        if arm != "head":
            for ref in ["A", "six", "rc"]:
                r[ref] = paired(m, x[ref])
        if "revert" + arm in x:
            r["finish"] = paired(m, x["revert" + arm])
            r["delivery"] = paired(x["revert" + arm], x["A"])
            delta = [
                [
                    (sum(i) - sum(j) - sum(y) + sum(z)) * 25
                    for i, j, y, z in zip(*block, strict=True)
                ]
                for block in zip(m, x["revert" + arm], x["rc"], x["A"], strict=True)
            ]
            r["interaction"] = effect(delta)
            assert (
                abs(
                    r["rc"]["openings"][0]
                    - r["delivery"]["openings"][0]
                    - r["interaction"]["openings"][0]
                )
                < 0.00002
            )
        d[arm] = r
    if "512" in x:
        for arm in [
            "64",
            "128",
            "256",
            "product",
            "random",
            "equal",
            "priced",
            "learned",
            "context",
            "shared_cut",
            "shared_gate",
            "scatter",
        ]:
            d[arm]["vs512"] = paired(x[arm], x["512"])
            d[arm]["vsLearned"] = paired(x[arm], x["learned"])
    return d


def utility(v):
    return 24 * ((v > 0) - (v < 0)) + v


def stability(group):
    # Compare winner sets and within-root ordinal signs without breaking ties.
    counts = dict(
        roots=0,
        overlap=0,
        same=0,
        bothUnique=0,
        uniqueMatch=0,
        ordered=0,
        reversed=0,
        tied=0,
        possible=0,
    )
    for x, y in group:
        p, q = [{i for i, v in enumerate(vs) if v == max(vs)} for vs in (x, y)]
        counts["roots"] += 1
        counts["overlap"] += int(bool(p & q))
        counts["same"] += int(p == q)
        counts["bothUnique"] += int(len(p) == len(q) == 1)
        counts["uniqueMatch"] += int(p == q and len(p) == 1)
        for a, b in combinations(range(len(x)), 2):
            t = (x[a] - x[b]) * (y[a] - y[b])
            counts["possible"] += 1
            counts["ordered" if t > 0 else "reversed" if t < 0 else "tied"] += 1
    return counts


def reliability(j, hs=range(6)):
    groups = {}
    costs = {}
    gains = {}
    for h in hs:
        data = get(f"teach-{h}-{j}.gz")
        clock = get(f"clock-{h}-{j}.json")
        for a, d in data.items():
            lines = d["lines"]
            cc = clock["arms"][a]
            for arm in [a, "priced"] if a == "A" else [a]:
                expensive = arm == "priced"
                chosen = lines if expensive else lines[:640]
                totals = costs.setdefault(
                    arm, dict(cpu=0, labels=0, roots=0, plies=0, fit=0)
                )
                totals["cpu"] += cc["cpu"] + (
                    cc["extra"] + cc["refit"] if expensive else 0
                )
                totals["roots"] += len(chosen)
                totals["fit"] += len(chosen) - 128
                totals["labels"] += sum(len(z) for group in chosen for z in group)
                totals["plies"] += sum(
                    len(p) // 2 for group in chosen for z in group for p, _ in z
                )
            for n, t in d["trials"].items():
                gains.setdefault(a + n, []).append(t["gain"])
            for trial, rep in zip(lines[512:640], d["second"], strict=True):
                f = [utility(z[0][1]) for z in trial]
                x = [utility(z[1][1]) for z in trial]
                y = [utility(z[1]) for z in rep]
                groups.setdefault(a + "Random", []).append((x, y))
                groups.setdefault(a + "Both", []).append(
                    ([i + t for i, t in zip(f, x)], [i + t for i, t in zip(f, y)])
                )
    return dict(
        cost=costs,
        private=gains,
        agreement={a: stability(z) for a, z in groups.items()},
    )


def local(j):
    allrows = [get(f"local-{h}-{j}.gz") for h in range(6)]
    metrics = {}
    for name in allrows[0][0]["candidates"]:
        fits = []
        changes = 0
        for rows_ in allrows:
            dif = []
            for r in rows_:

                def points(a):
                    return sum(
                        (t > 0) - (t < 0)
                        for p, t in r["lines"][str(r["candidates"][a])]
                    )

                dif.append((points(name) - points("rc")) * 25)
                changes += int(r["candidates"][name] != r["candidates"]["rc"])
            fits.append(mean(dif))
        metrics[name] = dict(fits=ci(fits), changes=changes)
    return metrics


def boundaries():
    res = []
    for h in range(6):
        r = get(f"fit-{h}.gz")
        c = r["records"][-1]["definition"]["choice"]

        def point(key):
            return 50 + 50 * r["totals"][key][0] / 128

        res.append(
            dict(
                fit=h,
                **c,
                transfer=get("crossfit.json")[h],
                cutScores=[point("cut" + str(i)) for i in range(16, 33)],
                contextScore=point("when" + c["gate"]),
            )
        )
    return res


if __name__ == "__main__":
    for kind in sys.argv[1:] or [
        "reliability",
        "boundary",
        "one",
        "two",
        "local",
        "uct300",
        "uct1000",
        "edax",
        "azg",
    ]:
        if kind == "reliability":
            v = [reliability(j) for j in range(4)]
        elif kind == "boundary":
            v = boundaries()
        elif kind == "local":
            v = [local(j) for j in range(4)]
        else:
            v = panel(kind)
            print(
                kind,
                {
                    a: round(r["openings"][0], 2)
                    for a, r in v.items()
                    if not a.startswith("revert")
                },
                flush=True,
            )
        put(kind + "-summary.json", v)
