"""Private removals and suppression across successive contexts. No solver labels."""

import numpy as np
from compose import table, apply, make, row_values, data
from spend import interval
from qualify import plans
from pathlib import Path

steps = plans["step5"]


def features(split):
    n, o, y, e, f = data(split)
    mask = make(f)
    v, c = row_values(o, y)
    return e, np.concatenate((mask, mask ^ 127)), v, c


def prepare(split):
    e, mask, v, c = features(split)
    k = np.arange(len(e))

    def prediction(plan):
        p = apply(mask, plan, e)
        return v[p, k], c[p, k]

    return prediction


def fit():
    # Learn which steps to keep only from a separate validation stream.
    trial = prepare("validate")
    rows = []
    retained = {}
    for size in range(1, 6):
        for signed in (False, True):
            p = steps[:size]
            best = 0
            chosen = []
            for bits in range(1 << size):
                proposed = [row for i, row in enumerate(p) if bits >> i & 1]
                delta = trial(proposed)[0] - trial([])[0]
                gain = delta.clip(min=0).sum()
                loss = (-delta).clip(min=0).sum()
                objective = gain - loss if signed else gain
                if objective > best:
                    best = objective
                    chosen = proposed
            retained[size, signed] = chosen
            rows.append(
                [
                    size,
                    "signed" if signed else "positive",
                    int(best),
                    ";".join(str(steps.index(r) + 1) for r in chosen),
                ]
            )
    table("suppress.csv", "after objective points chosen", rows)
    return retained


def inspect():
    retained = fit()
    rows = []
    active = []
    for h in ["fresh", "shift"]:
        trial = prepare(h)
        seq = Path(f"work/iii/{h}.features.in").read_text().splitlines()
        for j in range(1, 6):
            full, choice = trial(steps[:j])
            for signed in [False, True]:
                chosen = retained[j, signed]
                a = trial(chosen)[0]
                v = a - full
                active.append(
                    [
                        h,
                        j,
                        "signed" if signed else "positive",
                        int(sum(v > 0)),
                        int(sum(v < 0)),
                        int(v.sum(dtype=np.int64)),
                        *interval(seq, v / 2),
                    ]
                )
            for i in range(j):
                without, m = trial(steps[:i] + steps[i + 1 : j])
                effect = full - without
                early = trial(steps[: i + 1])[0] - trial(steps[:i])[0]
                rows.append(
                    [
                        h,
                        j,
                        i + 1,
                        int((choice != m).sum()),
                        int(sum(effect > 0)),
                        int(sum(effect < 0)),
                        int(effect.sum(dtype=np.int64)),
                        int(sum((early > 0) & (effect < 0))),
                        int(sum((early < 0) & (effect > 0))),
                        int(sum((early != 0) & (effect == 0))),
                    ]
                )
    table(
        "drop.csv",
        "split depth removed moves better_with worse_with net once_helped_now_harms once_harmed_now_helps erased",
        rows,
    )
    table("select.csv", "split depth objective improved damaged net pp lo hi", active)


inspect()
