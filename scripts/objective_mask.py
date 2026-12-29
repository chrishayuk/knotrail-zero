"""Ablate uniform-target boards with no rejected move, keeping loss scaling fixed."""

from objective_diagnostic import distribution, evidence, matrix, optimum, root
from pathlib import Path
import numpy as np
import csv


def main():
    seq, _, _, q, truth = evidence()
    legal = np.isfinite(truth)
    good = truth == truth.max(1, keepdims=True)
    approx = q >= q.max(1, keepdims=True) - 0.1
    original = list(csv.DictReader((root / "diagnostic.csv").open()))
    with (root / "mask.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow("vocabulary evidence active ce masked_ce order gap_bound".split())
        for name in ["direct", *[f"structural-{s}" for s in range(301001, 301004)]]:
            path = (
                Path("results/championship/direct.model")
                if name == "direct"
                else Path("results/structure", name + ".model")
            )
            features = matrix(seq, path, legal)
            for source, subset in [("reply_set", approx), ("exact_set", good)]:
                mask = (legal & ~subset).any(1)
                t = distribution(subset) * mask[:, None]
                y, _, gap = optimum(features, legal, "masked", t)
                previous = {
                    r["objective"]: r["correct"]
                    for r in original
                    if r["vocabulary"] == name
                    and r["evidence"] == source
                    and r["fit"] == "optimum"
                }
                row = [
                    name,
                    source,
                    mask.sum(),
                    previous["ce"],
                    good[np.arange(len(y)), y].sum(),
                    previous["order"],
                    f"{gap:.3g}",
                ]
                out.writerow(row)
                print(*row, flush=True)


if __name__ == "__main__":
    main()
