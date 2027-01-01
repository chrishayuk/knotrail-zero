"""External post-hoc test of a longer fixed computation on every edge string."""

import itertools
import numpy as np
from chain import programs, steps
from compare import table

strings = np.array(list(itertools.product([-1, 0, 1], repeat=8)), dtype=np.int8)
edges = [
    list(range(8)),
    list(range(56, 64)),
    list(range(0, 64, 8)),
    list(range(7, 64, 8)),
]
# All orientations are tested with the remaining board blank.
rows = []
for p in programs:
    for i, e in enumerate(edges):
        b = np.zeros((len(strings), 64), dtype=np.int8)
        b[:, e] = strings
        data = b, np.zeros_like(b, dtype=bool)
        series = list(steps(data, p))
        assert len(series) <= 6
        for cap in range(6):
            current = series[min(cap, len(series) - 1)]
            missing = series[-1] & ~current
            rows.append(
                [
                    p["seed"],
                    i,
                    cap,
                    len(b),
                    int(missing.sum()),
                    int(missing.any(axis=1).sum()),
                ]
            )
table("bounds.csv", "seed edge cap strings extra_from_closure differing_strings", rows)
