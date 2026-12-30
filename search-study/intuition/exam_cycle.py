from record import value, table
from streams import corpus, unpack
from defaults import arms, inputs, checkpoints, choose
from compare import interval
from fetch import raw
import numpy as np

scores = []
cost = []
for tag, seed, n, edge in [
    ("uniform", 687350, 4096, False),
    ("shift", 687351, 1024, True),
]:
    corpus(tag, seed, n, edge)
    boards, v = unpack(tag)
    pred = {}
    for k in range(3):
        x = inputs(k, boards)
        for arm in arms:
            for t, prog in enumerate(checkpoints(k, arm)):
                for rem in [False, True] if t == 5 and arm == "invent" else [False]:
                    m, gap = choose(x, prog, rem)
                    pred.setdefault(("removed" if rem else arm, t), []).append(
                        (x["m"][np.arange(n), m], gap)
                    )
    labels = []
    for line in value.archive.call("inspect", raw(boards)).splitlines():
        r = list(map(int, line.split()))
        labels.append(dict(zip(r[::2], r[1::2], strict=True)))

    def good(m):
        return np.array(
            [z[i] == max(z.values()) for z, i in zip(labels, m, strict=True)]
        )

    top = good([max(q, key=q.get) for q in v])
    outcomes = {
        key: np.array([good(m) for m, g in panel]) for key, panel in pred.items()
    }
    initial = outcomes["invent", 0]
    for (arm, t), hit in outcomes.items():
        prev = outcomes.get((arm, t - 1), initial)
        seen = np.logical_or.reduce(
            [outcomes.get((arm, i), initial) for i in range(t)] or [initial]
        )
        scores.append(
            [
                tag,
                arm,
                t,
                hit.size,
                hit.sum(),
                (hit & ~prev & ~seen).sum(),
                (hit & ~prev & seen).sum(),
                (~hit & prev).sum(),
                *interval((hit.astype(int) - initial).mean(0).tolist()),
            ]
        )
        gap = np.stack([g for m, g in pred[arm, t]])
        for order, rank in [
            ("margin", gap),
            ("random", np.random.default_rng(seed).random(gap.shape)),
        ]:
            pos = rank.argsort(axis=1, kind="stable").argsort(axis=1)
            for pct in [0, 1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 75, 100]:
                cost.append(
                    [
                        tag,
                        arm,
                        t,
                        order,
                        pct,
                        *interval(
                            np.where(pos < n * pct // 100, top, hit).mean(0).tolist()
                        ),
                    ]
                )
table(
    "cycles.csv", "family arm cycle n optimal new recovered lost delta low high", scores
)
table("cost.csv", "family arm cycle order percent accuracy low high", cost)
