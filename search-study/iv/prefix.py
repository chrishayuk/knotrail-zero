"""Exploratory refinement of the 512 to 1,024 game interval."""

import numpy as np
from chain import programs
from persistence import learn, stream
from compare import table

rows = []
for i, p in enumerate(programs):
    prior = programs[i - 1]
    sites = np.isin(np.arange(64), prior["base"])
    data = stream(p["seed"])
    for n in range(512, 1025, 32):
        b, y = sample = tuple(x[:n] for x in data)
        new = ((b != 0).sum(axis=0) >= 100) & ~((b != 0) & y).any(axis=0)
        # Exact first-stage recovery requires the correct sites. With
        # identical sites both arms call precisely the same fitter.
        exact = sorted(learn(sample, sites, True)) == sorted(prior["first"])
        rows.append(
            [
                p["seed"],
                n,
                int(new.sum()),
                int(exact and np.array_equal(new, sites)),
                int(exact),
            ]
        )
table("prefix.csv", "seed games sites restart transferred", rows)
