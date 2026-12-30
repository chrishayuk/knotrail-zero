"""Compare switches on the original played turns and on counterfactual games."""

import gzip
import csv
import numpy as np
from base import util, table, execute
from compare import interval
from collections import Counter


def main():
    values = np.full((3, 128, 2, 3), -1)
    counts = Counter()
    for k in range(3):
        games = (
            gzip.decompress((util.out / f"impact-{k}.gz").read_bytes())
            .decode()
            .splitlines()
        )
        recorded = {
            (int(j), int(s)): int(z)
            for j, arm, s, z, _ in csv.reader(games)
            if arm == "6"
        }
        rows = execute(
            f"oracle-{k}.gz",
            "oracle",
            k,
            "".join(
                line + "\n" for line in games if line.split(",")[1] == "5"
            ).encode(),
        )
        for line in rows:
            tag, *data = line.split(",")
            j, s, *v = map(int, data)
            if tag == "game":
                full, once, oracle, _ = v
                assert recorded[j, s] == once and oracle >= max(full, once)
                assert values[k, j - 6000, s, 0] < 0
                values[k, j - 6000, s] = [full, once, oracle]
            else:
                t, left, c, hits, n, a, b, va, vb, best = v
                assert tag == "turn" and bool(c == 4) == (a != b)
                counts[c, "n"] += 1
                if left <= 8:
                    counts[c, "late"] += 1
                    counts[c, "full_suboptimal"] += int(va < best)
                    counts[c, "one_suboptimal"] += int(vb < best)
                    counts[c, "better"] += int(va > vb)
                    counts[c, "worse"] += int(va < vb)
                    counts[c, "rescued"] += int(vb == best > va)
    assert (
        values.min() >= 0
        and sum(counts[c, "n"] for c in range(5)) == 4858
        and counts[3, "n"] + counts[4, "n"] == 286
    )
    cols = "n late full_suboptimal one_suboptimal better worse rescued"
    table(
        "bottleneck.csv",
        "mechanism " + cols,
        [
            [name, *[counts[c, f] for f in cols.split()]]
            for c, name in enumerate(
                ["outside", "constant", "below_margin", "tie_only", "switch"]
            )
        ],
    )
    full, once, oracle = np.moveaxis(values, 3, 0)
    rows = []
    for name, a in [
        ("full", full),
        ("one", once),
        ("pick_game", np.maximum(full, once)),
        ("pick_turn", oracle),
    ]:
        score = a.sum(axis=2) * 25
        delta = (a - full).sum(axis=2) * 25
        rows.append(
            [
                name,
                *interval(score.mean(axis=0).tolist()),
                *interval(delta.mean(axis=0).tolist()),
                (a > full).sum(),
                *score.mean(axis=1),
            ]
        )
    table("oracle.csv", "choice score lo hi delta d_lo d_hi improved h1 h2 h3", rows)


if __name__ == "__main__":
    main()
