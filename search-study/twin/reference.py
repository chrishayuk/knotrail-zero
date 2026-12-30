"""Additional Direct control fixed by pre-cup VALUE score, independent of new rankings."""

from shared import table, out
import ocup
from compare import check
from record import value
from scorecard import interval
from unittest.mock import patch
import numpy as np
import csv
import gzip

r = next(
    r
    for r in csv.DictReader((value.out / "scores.csv").open())
    if r["family"] == "all" and r["readout"] == "local"
)
best = max(range(3), key=lambda i: float(r[f"h{i}"]))
assert best == 1


def ref(boards, allfits):
    assert not allfits
    moves, us = ocup.policy(boards, best)
    return moves, None, us, 0.0


if __name__ == "__main__":
    roots = ocup.roots()
    rows = []
    for kind, plan in [
        ("core", [("random", 24), ("30", 48), ("100", 96), ("300", 64), ("ab", 32)]),
        ("deep", [("1000", 24), ("3000", 8), ("10000", 4)]),
        ("standard", [("100", 8)]),
        ("external", [("edax1", 12), ("edax3", 12), ("net", 12)]),
    ]:
        dest = f"ref-{kind}.gz"
        with patch.object(ocup, "vote", ref):
            ocup.run(kind, [(0, o, n) for o, n in plan], dest)
        points = {o: np.full((n, 2), -1.0) for o, n in plan}
        for line in gzip.open(out / dest, "rt"):
            arm, opp, i, seat, z, path, *ticks = line.split()
            assert arm == "0" and check(path, int(seat), None) == int(z)
            start = "" if kind == "standard" else roots[int(i)]
            assert path.startswith(start) and len(path) == len(start) + 2 * len(ticks)
            points[opp][int(i), int(seat)] = int(z) / 2
        for opp, x in points.items():
            assert (x >= 0).all()
            rows.append([best, kind, opp, x.size, *interval(x.mean(1))])
    table("reference.csv", "fit format opponent games pct low high", rows)
