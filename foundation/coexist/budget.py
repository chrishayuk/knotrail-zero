"""Exploratory same-count comparisons. Preserve identities of every changed win."""

import numpy as np
from players import load, write, out


def compare(rows):
    flags = np.array([[v for v, _ in r["proofs"]] for r in rows])
    margins = np.array([r["margins"] for r in rows])

    def wins(order, n):
        scores = np.sign(margins[:, order, :n]).sum(axis=2)
        k = np.asarray(order)[np.argmax(scores, axis=1)]
        return flags[np.arange(len(rows)), k]

    results = {}
    for order, n in [(list(range(8)), 8), ([0, 1, 3, 4, 6], 8)]:
        y = wins(order, n)
        source = flags[:, 6:].max(axis=1)
        count = n * len(order)
        for pair in ([7, 6], [6, 7]):
            x = wins(pair, count // 2)
            levels, freq = np.unique(y - x, return_counts=True)
            draws = np.random.default_rng(919501).multinomial(
                len(x), freq / len(x), 20000
            )

            def ids(mask):
                return np.flatnonzero(mask).tolist()

            results[f"{count}-{pair[0]}"] = dict(
                rollouts=count,
                order=order,
                source_order=pair,
                wins=int(sum(y)),
                baseline=int(sum(x)),
                source_ceiling=int(sum(source)),
                gained=ids(y > x),
                lost=ids(x > y),
                outside=ids(y > source),
                ci=np.quantile(draws @ levels, [0.025, 0.975]).tolist(),
            )
    return results


if __name__ == "__main__":
    d = compare(load(out / "replica.gz")["rows"])
    write(out / "budget.json", d)
    for k, v in d.items():
        print(
            k,
            v["wins"],
            v["baseline"],
            len(v["gained"]),
            len(v["lost"]),
            len(v["outside"]),
            v["ci"],
        )
