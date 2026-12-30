"""Estimate incremental private benefit with all target histories held outside practice."""

import numpy as np
from curriculum import methods, controls, work, out, sha, read, put, run, cpu


def xy(r):
    x = np.mean([d["x"][d["choice"]] for d in r["decisions"]], axis=0)
    y = (r["fit"]["initial_loss"] - r["fit"]["after"]["loss"]) / 1e12
    assert y >= 0
    return x, y


def fit(group):
    ids = [h for h in range(12) if h // 6 != group]
    rows = [xy(r) for h in ids for m in controls for r in read(out / f"{m}-{h}.gz")]
    x, y = map(np.asarray, zip(*rows))
    assert x.shape == (420, 9)
    center = x.mean(0)
    scale = np.maximum(x.std(0), 1e-10)
    z = (x - center) / scale
    beta = (
        np.linalg.solve(z.T @ z + 32 * np.eye(x.shape[1]), z.T @ (y - y.mean())) / scale
    )
    return dict(train=ids, coef=beta.tolist(), offset=float(y.mean() - center @ beta))


if __name__ == "__main__":
    t = cpu()
    params = [fit(group) for group in range(2)]
    fit_time = cpu() - t
    put(out / "rules.json", params)
    for h in range(12):
        if not (work / f"learned-{h}.json").exists():
            run(h, "learned", params[h // 6])
    files = [out / "rules.json"] + [
        out / f"{m}-{h}.gz" for m in methods for h in range(12)
    ]
    put(out / "lock.json", {f.name: sha(f.read_bytes()) for f in files})
    if not (out / "cpu.gz").exists():
        put(
            out / "cpu.gz",
            dict(
                fit=fit_time,
                arms={
                    m: [read(work / f"{m}-{h}.json") for h in range(12)]
                    for m in methods
                },
            ),
        )
