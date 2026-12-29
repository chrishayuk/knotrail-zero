"""Post-match learning curve. Score in memory only. No further matches or search."""

import sys
from pathlib import Path

import numpy as np
from privileged_fit import data, matrix, condition, optimize, objective
from privileged_data import save, lab, seeds, split, root


def score(x, y, w):
    scores = np.full(y.shape, -np.inf)
    scores[y > 0] = x @ w
    best = y.max(1)
    consequential = ((y > 0) & (y < best[:, None])).any(1)
    got = y[np.arange(len(y)), scores.argmax(1)]
    return [
        consequential.sum(),
        (consequential & (got == best)).sum(),
        round(100 * (got == best)[consequential].mean(), 4),
    ]


def scale(stream):
    seq, y, visits, _ = data(stream)
    rows, _ = split()
    ids = np.array([int(r.split()[0]) for seed, _, r in rows if seed == stream])
    assert len(seq) == 2 * len(ids)
    template = Path(f"results/structure/structural-{stream}.model")
    held = dict(r.split() for r in (lab / "holdout.txt").read_text().splitlines())
    test = np.array([["XLDW".index(c) for c in v] for v in held.values()])
    tx = matrix(template, list(held), test > 0, 576)
    lines = []
    for games in (8, 32, 128, 512, 1024):
        n = int((ids < games).sum())
        idx = np.r_[0:n, len(ids) : len(ids) + n]
        targets = y[idx]
        legal = targets > 0
        x = matrix(template, [seq[i] for i in idx], legal, 576)
        if games == 1024:
            p = lab / f"exact-576-{stream}.diagnostic"
            w = np.array([float(r.split()[1]) for r in p.read_text().splitlines()[1:]])
        else:
            fn = objective(
                x, legal, targets == targets.max(1, keepdims=True), visits[idx], "exact"
            )
            w, _ = optimize(fn, np.zeros(576), condition(x, legal), "exact")
        row = [
            stream,
            games,
            n,
            *score(x[: legal[:n].sum()], targets[:n], w),
            *score(tx, test, w),
        ]
        print(row, flush=True)
        lines.append(",".join(map(str, row)) + "\n")
    save(lab / f"scale-{stream}.csv", "".join(lines))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        scale(int(sys.argv[1]))
    else:
        save(
            root / "scale.csv",
            "history,games,rows,fit_n,fit_correct,fit_pct,test_n,test_correct,test_pct\n"
            + "".join((lab / f"scale-{s}.csv").read_text() for s in seeds),
        )
