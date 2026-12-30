"""Post-league experiment. Fit only from newly sampled visits."""

from evidence import save
from rollouts import roots, run, parse
from queries import Address, from_batch
from learn_questions import fit
import json
import sys
import numpy as np


def study(k):
    n = 3840
    boards = roots(685000 + k, n, f"practice-{k}.txt")
    filename = f"practice-{k}.gz"
    if "run" in sys.argv:
        run(boards, 685100 + 10 * k, filename)
    q = from_batch(Address(k, boards))
    a, c = q.moves.T
    v = list(parse(filename))
    assert len(v) == 4 * n and all(sum(z.values()) == 511 for z in v)
    d = np.array([z[c[i % n]] - z[a[i % n]] for i, z in enumerate(v)]).reshape(4, n)
    ids = np.arange(n) // 20
    strategies = {
        "single": np.sign(d[0]),
        "sum": np.sign(d.sum(0)),
        "agreement": (d > 0).all(0).astype(int) - (d < 0).all(0),
    }
    for label, y in strategies.items():
        cfg = {
            key: fit(q, ids, y, k, op)
            for op, key in enumerate(["local", "global", "located"])
        }
        save(f"{label}-{k}.json", json.dumps(cfg) + "\n")
        print(k, label, flush=True)


if __name__ == "__main__":
    for k in range(3):
        study(k)
