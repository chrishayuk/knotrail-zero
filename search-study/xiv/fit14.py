"""Fit only on autonomous continuation records from histories 1, 2, 3."""

from common14 import (
    Sampler,
    out,
    work,
    old,
    training,
    cpu,
    receipt,
    prior,
    read,
    put,
    run,
    pairs,
    canonical,
)
from learn13 import fixed, save, sha, fit, line, predict
from statistics import mean
import numpy as np
import json


def tree(x, y, start, end):
    t = fit(x[:, start:end], y, depth=3)

    def shift(node):
        if "col" in node:
            node["col"] += start
            shift(node["left"])
            shift(node["right"])

    shift(t)
    return t


def collect():
    sampler = Sampler(
        prior() | {canonical("c", *v[:2]) for v in read(out / "screen.gz")}
    )
    fixtures = read(out / "screen.json")["fixtures"]
    cfg = work / "fixed"
    save(cfg, "\n".join(fixed) + "\n")
    for s in training:
        samples = {}
        for key in sorted(k for k in fixtures if k.startswith(f"{s}-train-")):
            j = int(key.split("-")[-1])
            rows, visits = sampler.sample("train", key, 256, 181000000 + s * 1000 + j)
            raw = run("inspect", key, cfg, body=pairs(rows))
            for r, trace in zip(rows, raw.splitlines(), strict=True):
                f, m, *_ = json.loads(trace)
                assert r[3:5] == m[:2] and r[5] == f[:15] and len(f) == 38
                r[5] = f
            samples[key] = dict(rows=rows, visits=visits)
        put(out / f"teach-{s}.gz", samples)


def main():
    t = cpu()
    collect()
    receipt("teach", t)
    t = cpu()
    ensembles = []
    data = []
    for s in training:
        rows = [row for k in read(out / f"teach-{s}.gz").values() for row in k["rows"]]
        x = np.asarray([r[5] for r in rows])
        data.extend(x)
        z = np.asarray([r[6] for r in rows]).reshape(-1, 6, 2)
        delta = (z[:, :, 1] - z[:, :, 0]) / 2
        target = (delta[:, :2].mean(axis=1) + delta[:, 2:].mean(axis=1)) / 2
        idx = np.random.default_rng(182000000 + s).integers(
            0, len(x), size=(12, len(x))
        )
        ensembles.append(
            {
                k: [tree(x[ix], target[ix], a, b) for ix in idx]
                for k, a, b in [
                    ("ranks", 0, 22),
                    ("local", 22, 38),
                    ("expanded", 0, 38),
                ]
            }
        )
        print(s, len(x), target.mean(), flush=True)
    rate = mean(
        int(all(predict(m["expanded"], x) > 0 for m in ensembles)) for x in data
    )
    put(out / "trees.gz", ensembles)
    assert (
        sha((old / "c-learn.gz").read_bytes())
        == read(old / "lock.json")["files"]["c-learn.gz"]
    )
    historic = read(old / "c-learn.gz")["models"]
    cfg = (
        fixed
        + [line(t[tag]) for tag in ("ranks", "local", "expanded") for t in ensembles]
        + [line(t["expanded"]) for t in historic]
        + [f"mean 1 -1 {rate}"]
    )
    save(out / "frozen.txt", "\n".join(cfg) + "\n")
    files = [
        "frozen.txt",
        "screen.json",
        "screen.gz",
        "trees.gz",
        *[f"teach-{s}.gz" for s in training],
    ]
    put(
        out / "lock.json",
        dict(
            files={f: sha((out / f).read_bytes()) for f in files},
            names=[
                "off",
                "full",
                "quarter",
                "half",
                "threequarters",
                "ranks",
                "local",
                "expanded",
                "xiii",
                "unanimous",
            ]
            + [f"{name}{j}" for j in range(4) for name in ["coin", "rate"]],
            rate=rate,
        ),
    )
    receipt("fit", t)


if __name__ == "__main__":
    main()
