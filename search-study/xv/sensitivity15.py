"""Descriptive nested subsamples. This is finite-pool sensitivity, not new evidence."""

import numpy as np
from measure15 import teach, sizes
from evidence15 import out, read, put, cpu, receipt, families


def simulate(kind, i):
    keys = read(out / "offers.json")[kind]
    y = teach(keys, i)
    cases = [read(out / f"exam-{i}-{k}.gz") for k in keys]
    d = np.array([[(r[2][1] - r[1][1]) / 2 for r in c["proof"]] for c in cases])
    f = np.array([[r[2][7] for r in c["trace"]] for c in cases])
    seed = 194000000 + families.index(kind) * 100 + i
    ties = np.random.default_rng(seed).permutation(d.size)
    rng = np.random.default_rng(197000000 + seed)

    def value(x):
        j = np.lexsort((ties, -x.ravel()))[: len(keys) * 32]
        return float(d.ravel()[j].sum())

    raw = value(f)
    residual = y[:, 0] - y[:, 2]
    sums = {k: [] for k in sizes}
    for _ in range(500):
        err = np.cumsum(rng.permuted(residual, axis=1), axis=1)
        for k in sizes:
            sums[k].append(value(f + err[:, k - 1, None] / (k + 8)))
    return {
        str(k): dict(
            mean=float(np.mean(v)),
            quantiles=np.quantile(v, [0.1, 0.5, 0.9]).tolist(),
            above_raw=float(np.mean(np.array(v) > raw)),
            positive=float(np.mean(np.array(v) > 0)),
        )
        for k, v in sums.items()
    }


if __name__ == "__main__":
    t = cpu()
    put(
        out / "sensitivity.json",
        {f"{k}-{i}": simulate(k, i) for k in families for i in (0, 1)},
    )
    receipt("sensitivity", t)
