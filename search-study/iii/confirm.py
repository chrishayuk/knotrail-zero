"""Independent grid audit and paired uncertainty for stronger-teacher replication."""

from reversi_audit import check, interval, save, root, flipped, sym
import csv
import numpy as np


seen = set()
for seed in range(421081, 421084):
    for line in (root / f"s1024/{seed}.exposures").read_text().splitlines():
        a, b = map(int, line.split())
        assert not (a & b) and (a | b).bit_count() == 20
        seen.add(sym(a, b))
results = {opp: np.full((4, 256, 2), -1) for opp in [0, 30, 100]}
starts = {}
for row in csv.DictReader((root / "s1024/confirmation.csv").open()):
    k, seat, opp, model, score = [
        int(row[t]) for t in ["pair", "seat", "opponent", "id", "score_twice"]
    ]
    line = row["line"]
    assert check(line, seat, None) == score and results[opp][model, k, seat] == -1
    results[opp][model, k, seat] = score
    if k not in starts:
        b = {28: 1, 35: 1, 27: -1, 36: -1}
        for i, act in enumerate(bytes.fromhex(line[:32])):
            side = (-1) ** i
            f = flipped(b, side, act)
            assert f
            for p in f + [act]:
                b[p] = side
        key = sym(*(sum(1 << i for i, v in b.items() if v == s) for s in [1, -1]))
        assert key not in seen
        seen.add(key)
        starts[k] = line[:32]
    assert starts[k] == line[:32]
summary = []
for opp, scores in results.items():
    assert scores.min() >= 0
    data = 25 * scores.sum(axis=2)
    for name, pts in zip(
        ["empty", "421081", "421082", "421083", "mean"],
        [*data, data[1:].mean(axis=0)],
        strict=True,
    ):
        summary.append(
            [opp, name, *interval(pts.tolist()), *interval((pts - data[0]).tolist())]
        )
save("confirmation.csv", "opponent model score lo hi delta lo_delta hi_delta", summary)
