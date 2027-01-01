"""Two frozen replications of the quota exchange on disjoint positions."""

import random
import numpy as np
from common14 import read, put, out, cpu, receipt, Sampler
from qualify14 import initial, tasks, evaluate
from extra14 import extend, new_terms
from audit12 import truth
from learn13 import predict
from common14 import old
from statistics import mean


def collect():
    seen = initial()
    keys = sorted(new_terms())
    for k, i, _ in tasks():
        extend(seen, read(out / f"{k}-{i}.gz"))
    for k in keys:
        extend(seen, read(out / f"extra-{k}.gz"))
    for i in (0, 1):
        p = out / f"allocation-{i}.gz"
        if p.exists():
            extend(seen, read(p))
            continue
        t = cpu()
        sampler = Sampler(seen)
        data = {}
        for j, k in enumerate(keys):
            rows, _ = sampler.sample("challenge", k, 256, 187000000 + i * 100 + j)
            data[k] = dict(
                rows=rows,
                proof=evaluate(k, "proof", rows),
                trace=evaluate(k, "inspect", rows),
            )
        put(p, data)
        receipt(f"allocation-{i}", t)


def measure(panel):
    curves = read(out / f"allocation-{panel}.gz")
    models = [read(old / "c-learn.gz")["models"], read(out / "trees.gz")]
    data = []
    for key in sorted(curves):
        d = curves[key]
        for r, trace, trial in zip(d["rows"], d["trace"], d["proof"], strict=True):
            f, m, v, *_ = trace
            exact = truth("c", r)
            assert m[0] != m[1] and m == [q[0] for q in trial[1:]]
            for judge, j in zip(models, (8, 7)):
                assert (
                    abs(mean(predict(a["expanded"], f) for a in judge) - v[j]) < 1e-12
                )
            assert all(exact[a] == b for a, b, _ in trial[1:])
            data.append((v[8], v[7], (trial[2][1] - trial[1][1]) / 2))
    n = len(data)
    assert n == 1536
    ties = list(range(n))
    random.Random(188000000 + panel).shuffle(ties)
    orders = np.array([sorted(ties, key=lambda j: -data[j][c]) for c in (0, 1)])
    values = np.array([r[2] for r in data])

    def trial(repeats):
        quotas = []
        sums = []
        for order in orders:
            selected = np.repeat(order, repeats[order])
            quotas.append(np.bincount(selected[:256] // 256, minlength=6))
            z = np.zeros((6, 257))
            for j in range(6):
                z[j, 1:] = np.cumsum(values[selected[selected // 256 == j]])
            sums.append(z)
        metrics = [float(s[np.arange(6), q].sum()) for q in quotas for s in sums]
        return quotas, sums, metrics

    quotas, sums, metrics = trial(np.ones(n, dtype=int))
    rng = np.random.default_rng(189000000 + panel)
    diff = []
    for _ in range(2000):
        idx = rng.integers(0, 256, (6, 256)) + np.arange(6)[:, None] * 256
        _, _, v = trial(np.bincount(idx.ravel(), minlength=n))
        diff.append(100 * (v[1] - v[3]) / n)
    result = dict(
        keys=sorted(curves),
        quotas=[q.tolist() for q in quotas],
        points=metrics,
        uniform=float(values.sum() / 6),
        equal=[float((s[:, 42] + (s[:, 43] - s[:, 42]) * 2 / 3).sum()) for s in sums],
        uplift=100 * (metrics[1] - metrics[3]) / n,
        interval=np.quantile(diff, [0.025, 0.975]).tolist(),
    )
    print(panel, result, flush=True)
    return result


if __name__ == "__main__":
    collect()
    start = cpu()
    put(out / "allocation.json", [measure(i) for i in range(2)])
    receipt("allocation-analysis", start)
