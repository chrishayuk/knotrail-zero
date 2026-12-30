"""Post-hoc opportunity on archived ordinary positions only. No fitted artifact."""

from evidence import table
from diagnostic import population
from fetch import Address, evaluate, programs
from acquire import proposals
import numpy as np


def measure(family, k):
    states, _, labels = population(family + "-ordinary")
    b = Address(k, states)
    rows = []
    for op, name in [(0, "local"), (2, "global"), (4, "located"), (6, "blind")]:
        bank = proposals(k)
        bank[:, 0] = op
        frozen = programs(k)[0][{0: 0, 2: 2, 4: 4, 6: 6}[op]]
        assert all((bank == a).all(1).any() for a in frozen)
        for pool, rules in [("selected", frozen), ("full", bank)]:
            opportunities = []
            effects = np.zeros((2, len(rules)), int)
            for start in range(0, len(states), 512):
                cut = min(start + 512, len(states))
                beg = b.starts[start]
                chunk = encode_chunk(b, start, cut)
                x = evaluate(chunk, rules)
                for j in range(start, cut):
                    sl = slice(b.starts[j], b.starts[j] + b.sizes[j])
                    vals = np.array(list(labels[j].values()))
                    a = b.base[sl]
                    orig = vals[a.argmax()]
                    y = x[sl.start - beg : sl.stop - beg].astype(float) / 64
                    best = worst = orig
                    for side, w in enumerate([0.8, -0.8]):
                        v = vals[(a[:, None] + w * y).argmax(0)]
                        effects[side] += (v == max(vals)).astype(int) - int(
                            orig == max(vals)
                        )
                        best = max(best, v.max())
                        worst = min(worst, v.min())
                    opportunities.append([orig, max(vals), best, worst])
            orig, opt, best, worst = np.array(opportunities).T
            rows.append(
                [
                    family,
                    k,
                    name,
                    pool,
                    len(orig),
                    sum(orig == opt),
                    sum(best == opt),
                    sum(best > orig),
                    sum((best == opt) & (orig != opt)),
                    sum(worst < orig),
                    max(0, effects.max()),
                ]
            )
    print(rows[-4:], flush=True)
    return rows


def encode_chunk(b, start, stop):
    data = bytearray()
    for j in range(start, stop):
        data.extend(b.field[j].tobytes())
        data.append(b.sizes[j])
        data.extend(
            b.moves[b.starts[j] : b.starts[j] + b.sizes[j]].astype("u1").tobytes()
        )
    return data


if __name__ == "__main__":
    table(
        "ceiling.csv",
        "panel history arm bank n original ceiling better rescued at_risk best_fixed_gain",
        [
            r
            for panel in ("league", "random")
            for k in range(3)
            for r in measure(panel, k)
        ],
    )
