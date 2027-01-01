"""Fit without importing any exact policy outcomes."""

from collections import defaultdict, Counter
import numpy as np
import random
from evidence15 import read, put, out, xiv, previous, sha, work, cpu, receipt
from learn13 import fit, fixed, save, trace

sizes = [1, 4, 8, 16, 32, 64]


def targets(z):
    results = (np.array(z).reshape(-1, 6, 2) + 1) / 2
    y = (results[:, :2].mean(axis=1) + results[:, 2:].mean(axis=1)) / 2
    return y[:, 1] - y[:, 0], y[:, 1]


def offsets(d, f, a):
    n = len(d)
    err = d - f
    adj = err.sum() / (n + 8)
    se = np.std(np.r_[err, np.zeros(8)], ddof=1) / (n + 8) ** 0.5
    return dict(
        offset=float(adj),
        safe=float(adj - se),
        raw=float(err.mean()),
        gain=float(d.mean()),
        success=float(a.mean()) - 0.5,
    )


def group(x, d):
    return (
        int(x[0] >= 16) + int(x[0] >= 26),
        int(x[1]),
        int(np.sign(d)) * (1 + int(abs(d) > 0.25)),
    )


def fit_matched(i):
    file = previous / f"c-train{i}.gz"
    assert sha(file.read_bytes()) == read(previous / "lock.json")["sha"][file.name]
    left = read(file)["rows"]
    save(work / "fixed", "\n".join(fixed) + "\n")
    for row, tr in zip(left, trace("c", work / "fixed", left), strict=True):
        assert row[5] == tr[0][:15] and row[3:5] == tr[1][:2]
        row[5] = tr[0]
    right = [r for v in read(xiv / f"teach-{i+1}.gz").values() for r in v["rows"]]
    xy = []
    pools = []
    rng = random.Random(192000000 + i)
    for rows in (left, right):
        x = np.array([r[5] for r in rows])
        y = targets([r[-1] for r in rows])[0]
        xy.append((x, y))
        grouped = defaultdict(list)
        for j in rng.sample(range(len(x)), len(x)):
            grouped[group(x[j], y[j])].append(j)
        pools.append(grouped)
    pairs = [(a, b) for g in sorted(pools[0]) for a, b in zip(pools[0][g], pools[1][g])]
    rng.shuffle(pairs)
    n = len(pairs)
    assert n >= 64
    bootstrap = np.random.default_rng(192001000 + i).integers(0, n, (12, n))
    outmodels = {}
    for j, (x, y) in enumerate(xy):
        for name, idx in [
            ("matched", [p[j] for p in pairs]),
            ("random", rng.sample(range(len(y)), n)),
        ]:
            z = np.array(idx)
            outmodels[name + str(j + 13)] = dict(
                indices=idx,
                mean=float(y[z].mean()),
                trees=[fit(x[z[ix]], y[z[ix]], depth=3) for ix in bootstrap],
            )
    a, b = xy
    assert Counter(group(a[0][j], a[1][j]) for j, k in pairs) == Counter(
        group(b[0][k], b[1][k]) for j, k in pairs
    )
    print(i, n, flush=True)
    return outmodels


def main():
    t = cpu()
    for f, h in read(out / "teach-lock.json").items():
        assert sha((out / f).read_bytes()) == h
    models = [fit_matched(i) for i in range(3)]
    put(out / "matched.gz", models)
    frozen = {}
    for keys in read(out / "offers.json").values():
        for key in keys:
            for i in range(2):
                d = read(out / f"teach-{i}-{key}.gz")
                y, a = targets([r[-1] for r in d["rows"]])
                f = np.array(d["scores"])[:, 0]
                frozen[f"{i}-{key}"] = {
                    str(n): offsets(y[:n], f[:n], a[:n]) for n in sizes
                }
    put(out / "offsets.json", frozen)
    files = [
        out / k
        for k in ["offers.json", "matched.gz", "offsets.json", "teach-lock.json"]
    ] + [xiv / "frozen.txt"]
    put(out / "freeze.json", {str(f): sha(f.read_bytes()) for f in files})
    receipt("fit", t)


if __name__ == "__main__":
    main()
