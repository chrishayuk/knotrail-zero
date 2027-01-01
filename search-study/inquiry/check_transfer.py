"""Post-freeze holdout for ADDRESS-014. No search by any of the players."""

from evidence import archive, table, save, out
from queries import Address, from_batch, models, key_for, decide
from rollouts import roots
from fetch import raw
from games import replay
from rounds import state
from compare import interval, sym
import numpy as np
import gzip


def main():
    arms = ["local", "global", "flip", "trust", "prior", "blind"]
    methods = ["othello", "single", "sum", "agreement"]
    for k in range(3):
        for method in methods:
            models(method, k)
    boards = roots(685700, 1024, "new.txt")
    keys = {sym(*b) for b in boards}
    assert len(keys) == 1024
    for p in ["repeat", *(f"practice-{k}" for k in range(3))]:
        for line in (out / f"{p}.txt").read_text().splitlines():
            b, s = replay(8, [m if m < 64 else -1 for m in bytes.fromhex(line)])
            assert sym(*state(b, s)) not in keys
    votes = []
    moves = []
    for k in range(3):
        q = from_batch(Address(k, boards))
        moves.append(q.moves)
        votes.append(
            [
                [decide(q, models(method, k)[key_for(arm)], arm)[1] for arm in arms]
                for method in methods
            ]
        )
    # All decisions finished before assessment.
    data = archive.call("inspect", raw(boards))
    save("new-values.gz", gzip.compress(data, mtime=0))
    values = []
    for line in data.splitlines():
        raw_values = list(map(int, line.split()))
        values.append(dict(zip(raw_values[::2], raw_values[1::2], strict=True)))
    a, c, opt = np.array(
        [
            [
                [z[i], z[j], max(z.values())]
                for z, (i, j) in zip(values, ab, strict=True)
            ]
            for ab in moves
        ]
    ).transpose(2, 0, 1)
    actions = np.array(votes).transpose(1, 2, 0, 3)
    pred = np.where(actions, c, a)
    rows = []
    for i, key in enumerate(methods):
        for j, arm in enumerate(arms):
            x = pred[i, j]
            for ctrl, base in [
                ("frozen", a),
                ("single", pred[1, j]),
                ("global", pred[i, 1]),
            ]:
                diff = (x == opt).astype(int) - (base == opt)
                rows.append(
                    [
                        key,
                        arm,
                        ctrl,
                        x.size,
                        (base == opt).sum(),
                        (x == opt).sum(),
                        actions[i, j].sum(),
                        (x > base).sum(),
                        (x < base).sum(),
                        *interval(diff.mean(0).tolist()),
                    ]
                )
    table(
        "generalise.csv",
        "method arm versus n previous optimal swaps_from_frozen better worse delta low high",
        rows,
    )


if __name__ == "__main__":
    main()
