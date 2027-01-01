"""Exploratory check on the second, previously unused target-task probe."""

import numpy as np
from fit import read, sha, put, dest
from measure import interval
from screen_parents import feature_screen


def check():
    lock = read(dest / "r-lock.json")
    assert len(lock) == 120
    for f, expected in lock.items():
        assert sha((dest / f).read_bytes()) == expected
    diffs = {}
    outcomes = []
    for h in range(12):
        x, y, _ = feature_screen(h, h + 36)
        desc = read(dest / f"descriptor{h}.json")
        assert np.allclose(desc["x"], x, atol=1e-9)
        ranks = read(dest / f"order{h}.json")
        assert h not in ranks["train"]
        for m, order in ranks["orders"].items():
            assert sorted(order) == list(range(32))
            diffs.setdefault(m, []).append(
                float(y[order[:16]].mean() - y[order[16:]].mean())
            )
        outcomes.append(y.round(12).tolist())
    for m, values in diffs.items():
        print(m, interval(values, 1e6))
    put(
        dest / "r/probes.json",
        dict(
            responses=outcomes,
            differences={k: np.round(v, 12).tolist() for k, v in diffs.items()},
        ),
    )


if __name__ == "__main__":
    check()
