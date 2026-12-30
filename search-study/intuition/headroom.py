"""Post-hoc opportunity only. No imports from here during fitting."""

from record import table, value
from judge import model, panel, names
from queries import Address, from_batch
from compare import interval
from rounds import state
from games import replay
from investigate import visits, comparisons
import numpy as np
import sys


def archived(label):
    first = label == "first"
    paths = (
        (value.out / ("paths.txt" if first else "confirm.txt")).read_text().splitlines()
    )
    boards = []
    for path in paths:
        b, s = replay(8, [-1 if m == 64 else m for m in bytes.fromhex(path)])
        boards.append(state(b, s))
    results = []
    for line in value.load("values.gz" if first else "confirm-values.gz"):
        v = list(map(int, line.split()))
        results.append(dict(zip(v[::2], v[1::2], strict=True)))
    return boards, results


def inspect(label):
    boards, results = archived(label)
    vi = visits(
        boards, 687100 if label == "first" else 687110, label + ".gz", "run" in sys.argv
    )
    rows = []
    for k in range(3):
        q = from_batch(Address(k, boards))
        votes = panel(q, model("six", k))[0]
        if label == "first":
            prior = [
                r.split()[-1]
                for r in value.load("trace.gz")
                if r.startswith(f"six {k} ")
            ]
            for i, name in enumerate(names):
                assert np.array_equal(votes[name], [s[i] == "1" for s in prior])
        a, b, opt = np.array(
            [
                [z[i], z[j], max(z.values())]
                for z, (i, j) in zip(results, q.moves, strict=True)
            ]
        ).T
        local = np.where(votes["local"], b, a)
        arms = {
            name: np.where(votes[name], b, a)
            for name in ["route", "decline", "global", "compiled", "located", "chain"]
        }
        arms["all_families_oracle"] = np.maximum.reduce(
            [local, arms["global"], arms["located"], arms["chain"]]
        )
        arms["pair_oracle"] = np.maximum(a, b)
        d = comparisons(q.moves, vi)
        arms["one_search"] = np.where(d[0] == 0, local, np.where(d[0] > 0, b, a))
        arms["pooled_search"] = np.where(
            d.sum(0) == 0, local, np.where(d.sum(0) > 0, b, a)
        )
        arms["unanimous"] = np.where(
            (d > 0).all(0), b, np.where((d < 0).all(0), a, local)
        )
        arms["unrestricted_search"] = np.array(
            [
                z[max(s, key=s.get)]
                for z, s in zip(results, vi[: len(boards)], strict=True)
            ]
        )
        rows.append((local == opt, {key: x == opt for key, x in arms.items()}))
    local = np.array([row[0] for row in rows])
    for key in rows[0][1]:
        other = np.array([row[1][key] for row in rows])
        delta = other.astype(int) - local
        yield [
            label,
            key,
            other.size,
            (local & other).sum(),
            (local & ~other).sum(),
            (~local & other).sum(),
            (~local & ~other).sum(),
            (local | other).sum(),
            *interval(delta.mean(0).tolist()),
            *interval((~local & other).mean(0).tolist()),
        ]


if __name__ == "__main__":
    table(
        "headroom.csv",
        "cohort arm n both local_only other_only neither union net low high ceiling_gain ceiling_low ceiling_high",
        [r for label in ["first", "repeat"] for r in inspect(label)],
    )
