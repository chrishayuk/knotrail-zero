"""Post-analysis repeat. Frozen policies and a second population only."""

from ledger import archive, save, table, out
from examine import plans, auc
from queries import Address, from_batch
from games import replay
from rounds import state
from fetch import raw
from compare import sym, interval
from rollouts import roots
from unittest.mock import patch
import numpy as np
import gzip


def main():
    # Override only the earlier archive writer so the preceding studies stay immutable.
    with patch("rollouts.save", save):
        boards = roots(686901, 4096, "confirm.txt")
    held = {sym(*p) for p in boards}
    for path in (out / "paths.txt").read_text().splitlines():
        b, s = replay(8, [-1 if a == 64 else a for a in bytes.fromhex(path)])
        assert sym(*state(b, s)) not in held
    for k in range(3):
        with patch("rollouts.save", lambda filename, content: None):
            prior = roots(685000 + k, 3840)
        assert not held.intersection(sym(*p) for p in prior)
    queries = [from_batch(Address(k, boards)) for k in range(3)]
    choices = [plans(q, k, "six") for k, q in enumerate(queries)]
    binary = archive.call("inspect", raw(boards))
    save("confirm-values.gz", gzip.compress(binary, mtime=0))
    labels = []
    for line in binary.splitlines():
        w = list(map(int, line.split()))
        labels.append(dict(zip(w[::2], w[1::2], strict=True)))
    a, b, opt = np.array(
        [
            [
                [z[i], z[j], max(z.values())]
                for z, (i, j) in zip(labels, q.moves, strict=True)
            ]
            for q in queries
        ]
    ).transpose(2, 0, 1)
    outcomes = {
        key: np.where(np.array([z[0][key] for z in choices]), b, a)
        for key in choices[0][0]
    }
    rows = []
    for name, ctrl in [
        ("better25", "value25"),
        ("better25", "uncertain25"),
        ("better25", "random25"),
        ("value25", "uncertain25"),
        ("route", "local"),
        ("route", "random"),
        ("compiled", "decline"),
        ("compiled", "local"),
        ("local", "proposal"),
        ("route", "proposal"),
    ]:
        x = outcomes[name]
        y = outcomes[ctrl]
        d = (x == opt).astype(int) - (y == opt)
        rows.append(
            [
                name,
                ctrl,
                d.size,
                (x == opt).sum(),
                (y == opt).sum(),
                (x > y).sum(),
                (x < y).sum(),
                *interval(d.mean(0).tolist()),
            ]
        )
    table(
        "replication.csv",
        "policy vs n optimal control_optimal helped harmed delta low high",
        rows,
    )
    table(
        "ranking.csv",
        "fit risk_auc margin_risk better_auc margin_better",
        [
            [
                k,
                auc(o[3], a[k] < opt[k]),
                auc(-queries[k].gap, a[k] < opt[k]),
                auc(o[4], b[k] > a[k]),
                auc(-queries[k].gap, b[k] > a[k]),
            ]
            for k, o in enumerate(choices)
        ],
    )


if __name__ == "__main__":
    main()
