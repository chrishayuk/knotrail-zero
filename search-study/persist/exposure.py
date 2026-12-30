"""Same-board interventions. Read only the recorded new player's turns."""

from collections import Counter, defaultdict
import csv
import gzip
from util import programs, iv, out, table
from games import initial, capture
from mine import codebook, layers
from assess import infer, levels
from transfer import members
from verify import policy, score


def main():
    totals = defaultdict(Counter)
    for i, model in enumerate(levels()):
        book = codebook(programs[i])
        parent = policy(iv / f"results/{671104 + i}/4-1.policy")
        weights = [
            float(x)
            for x in (out / f"impact-{i}.weights")
            .read_text()
            .splitlines()[5]
            .split()[3:]
        ]
        with gzip.open(out / f"impact-{i}.gz", "rt") as f:
            for key, arm, seat, z, path in csv.reader(f):
                if arm != "5":
                    continue
                b = initial(8)
                for t, a in enumerate(bytes.fromhex(path)):
                    if a != 64:
                        if t >= 16 and t % 2 == int(seat):
                            left = 64 - len(b)
                            ops = [x for x in range(64) if capture(b, 8, x, 1)]
                            if len(ops) > 1:
                                phase = next(c for c in [4, 8, 16, 32, 64] if left <= c)
                                old = layers(b, book)["links"]
                                series = infer(b, old, model["2048"]["links"])
                                active = (series[-1] ^ old).bit_count()
                                extra = series[-1] != series[min(1, len(series) - 1)]
                                base = {p: score(parent, b, p) for p in ops}

                                def leaders(m):
                                    values = base.copy()
                                    for q in members(m | book[0]):
                                        for p in ops:
                                            dy = q // 8 - p // 8
                                            dx = q % 8 - p % 8
                                            if abs(dx) <= 1 and abs(dy) <= 1:
                                                idx = (
                                                    3 * ((dy + 1) * 3 + dx + 1)
                                                    + {0: 0, 1: 1, -1: 2}[b.get(q, 0)]
                                                )
                                                values[p] += weights[idx]
                                    return {
                                        p
                                        for p in ops
                                        if values[p] == max(values.values())
                                    }

                                full = leaders(series[-1])
                                assert a in full
                                once = leaders(series[min(1, len(series) - 1)])
                                previous = leaders(old)
                                totals[phase].update(
                                    dict(
                                        choices=1,
                                        additional=active > 0,
                                        repeat=extra,
                                        modified=previous != full,
                                        feedback=full != once,
                                        excluded=a not in once,
                                    )
                                )
                        inv = capture(b, 8, a, 1)
                        assert inv
                        b.update(dict.fromkeys(inv + [a], 1))
                    b = {a: -c for a, c in b.items()}
    cols = "choices additional repeat modified feedback excluded"
    table(
        "exposure.csv",
        "max_empty " + cols,
        [[k, *[c[v] for v in cols.split()]] for k, c in sorted(totals.items())],
    )


if __name__ == "__main__":
    main()
