"""Post-freeze forced-action budget sweep on the same 618 occurrences."""

from objective_diagnostic import root, matrix, optimum, evidence
import csv
import numpy as np
from pathlib import Path


def main():
    seq, _, _, q, truth = evidence()
    legal = np.isfinite(truth)
    good = truth == truth.max(1, keepdims=True)
    focus = (legal & ~good).any(1)
    depths = [16, 64, 256, 1024, 4096]
    values = np.full((5, 618, 7), -np.inf)
    raw = (root / "depth.txt").read_text().splitlines()
    assert len(raw) == 618
    for i, r in enumerate(raw):
        s, *v = r.split()
        assert s == seq[i]
        values[:, i, legal[i]] = np.array(v, float).reshape(-1, 5).T
    assert np.array_equal(values[1], q)
    features = matrix(seq, Path("results/championship/direct.model"), legal)
    with (root / "depth.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            "budget teacher contains_optimal pure exact fitted_order uniform_outcome_restricted gap_bound".split()
        )
        for budget, x in zip(depths, values):
            sets = x >= x.max(1, keepdims=True) - 0.10
            pred, _, gap = optimum(features, legal, "order", sets)
            stats = [
                good[np.arange(618), x.argmax(1)],
                (sets & good).any(1),
                (~sets | good).all(1),
                (sets == good).all(1),
                good[np.arange(618), pred],
            ]
            row = [
                budget,
                *[v[focus].sum() for v in stats],
                ((~focus) & (legal & ~sets).any(1)).sum(),
                f"{gap:.3g}",
            ]
            print(row, flush=True)
            out.writerow(row)


if __name__ == "__main__":
    main()
