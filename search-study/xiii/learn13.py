"""Outcome regressors. This module never reads exact assessment outcomes."""

import sys, json, subprocess
from pathlib import Path
from statistics import mean
import numpy as np

sys.path.insert(0, "search-study/xii")
from xii import (
    read,
    put,
    sha,
    pairs,
    offer,
    restrict,
    write_panel,
    cpu,
    out as previous,
)
from fit12 import fit

work = Path("work/xiii")
out = Path("search-study/xiii/results")
work.mkdir(exist_ok=True, parents=True)
out.mkdir(exist_ok=True, parents=True)
tags = ["margin", "groups", "expanded"]
names = [
    "off",
    "full",
    "quarter",
    "half",
    "threequarters",
    *tags,
    "transfer",
    "selective",
] + [f"{a}{i}" for i in range(4) for a in ["coin", "rate"]]


def panel(g, h=11):
    if g == "c":
        return "-"
    path = work / f"panel{h}"
    terms = offer(h, 7)[0]
    block = offer(11, 7)[1]
    write_panel(
        h + 1, dict(entry=terms, proposed=restrict(terms, block, 1), group=[]), path
    )
    return path


def call(g, cmd, f, rows, p=None):
    text = subprocess.check_output(
        [work / g / "run", cmd, p or panel(g), f], input=pairs(rows), text=True
    )
    data = [json.loads(line) for line in text.splitlines()]
    assert len(data) == len(rows)
    return data


def trace(g, models, rows):
    return call(g, "inspect", models, rows)


def receipt(name, elapsed):
    path = out / f"{name}-cpu.json"
    if not path.exists():
        put(path, elapsed)
    print(name, round(elapsed, 3), flush=True)


def evaluate(node, x):
    while "col" in node:
        node = node["left" if x[node["col"]] <= node["threshold"] else "right"]
    return node["value"]


def predict(trees, x):
    return mean(evaluate(t, x) for t in trees)


def emit(r):
    if "col" not in r:
        return "-1 " + str(r["value"])
    return f"{r['col']} {r['threshold']} " + emit(r["left"]) + " " + emit(r["right"])


def line(t):
    return f"mean {len(t)} " + " ".join(map(emit, t))


def save(f, text):
    if f.exists():
        assert f.read_text() == text
    else:
        f.write_text(text)


def train(g):
    start = cpu()
    models = []
    states = []
    for i in range(3):
        file = previous / f"{g}-train{i}.gz"
        assert sha(file.read_bytes()) == read(previous / "lock.json")["sha"][file.name]
        rows = read(file)["rows"]
        scores = trace(g, work / "fixed", rows)
        for r, (x, ms, *_) in zip(rows, scores):
            assert x[:15] == r[5] and len(x) == 38 and ms[:2] == r[3:5]
        X = np.array([v[0] for v in scores])
        states.extend(X)
        v = np.array([r[-1] for r in rows]).reshape(-1, 6, 2)
        delta = (v[:, :, 1] - v[:, :, 0]) / 2
        y = (delta[:, :2].mean(axis=1) + delta[:, 2:].mean(axis=1)) / 2
        idx = np.random.default_rng(174000 + i).integers(0, len(y), size=(12, len(y)))
        models.append(
            {
                tag: [fit(X[ix, :limit], y[ix], depth=3) for ix in idx]
                for tag, limit in zip(tags, [8, 15, 38])
            }
        )
    rate = mean(int(all(predict(m["expanded"], x) > 0 for m in models)) for x in states)
    put(out / f"{g}-learn.gz", dict(models=models, rate=rate))
    print(g, "estimated rate", rate, flush=True)
    receipt("fit-" + g, cpu() - start)
    return models, rate


fixed = [f"mean 1 -1 {v}" for v in [0, 1, 0.25, 0.5, 0.75]]


def main():
    save(work / "fixed", "\n".join(fixed) + "\n")
    fits = {g: train(g) for g in "oc"}
    for g in "oc":
        own, rate = fits[g]
        other = fits["c" if g == "o" else "o"][0]
        text = (
            fixed
            + [line(t[k]) for k in tags for t in own]
            + [line(t["expanded"]) for t in other]
            + [f"mean 1 -1 {rate}"]
        )
        assert len(text) == len(names)
        save(out / f"{g}-models.txt", "\n".join(text) + "\n")
    put(
        out / "lock.json",
        dict(
            names=names,
            files={
                f.name: sha(f.read_bytes())
                for g in "oc"
                for f in [out / f"{g}-learn.gz", out / f"{g}-models.txt"]
            },
        ),
    )


if __name__ == "__main__":
    main()
