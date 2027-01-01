"""After fitting, inspect the old failure and test every defence on fresh roots."""

import json
import random
import copy
import numpy as np
from common import use, table, store
from learn import names, Context, Model
from portable import parent, marks, scores, codes
from games import capture, replay, game
from late import values
from transfer import bit, coords
from compare import interval
from functools import lru_cache


@lru_cache(15000)
def inputs(k, us, other):
    b = {i: 1 if (us >> i) & 1 else -1 for i in range(64) if (us | other) >> i & 1}
    ms = sorted(a for a in range(64) if capture(b, 8, a, 1))
    if not ms:
        return np.array([], int), None
    seq = marks(b, 8)
    idx, m, w = parent(k, 8)
    board = np.array([1 if i not in b else 2 + (b[i] == -1) for i in range(64)] + [0])
    fired = (codes[board[idx[ms]]] & m).all(axis=2)
    prior = np.cumsum(fired * w, axis=1)[:, -1]

    def scorer(j, mark):
        return scores(j, 8, b, 1, ms, mark)

    z = scorer(k, seq[-1])
    result = np.column_stack(
        [
            z,
            prior,
            z - scorer(k, 0),
            z - scorer(k, seq[min(1, len(seq) - 1)]),
            scorer((k + 1) % 3, seq[-1]),
            scorer((k + 2) % 3, seq[-1]),
        ]
    )
    return np.array(ms), result


def observe(k, b, side):
    return inputs(k, *(bit(i for i in b if b[i] == c) for c in [side, -side]))


def choices(b, side):
    return [a for a in range(64) if capture(b, 8, a, side)]


def apply(b, s, a):
    inv = capture(b, 8, a, s)
    assert inv
    return b | dict.fromkeys([a, *inv], s)


def force(model, k, b, s, memory, arm):
    if s == 1:
        ms, z = observe(k, b, s)
    else:
        ms = choices(b, s)
    if len(ms) == 0:
        if not choices(b, -s):
            return sum(b.values()) > 0
        return force(model, k, b, -s, Context() if s == 1 else memory, arm)
    if s == -1:
        return all(force(model, k, apply(b, -1, a), 1, memory, arm) for a in ms)
    pred, frame, trust = model.decide(memory, ms, z, len(b) / 64)
    row = pred[arm]
    for a in ms[row == row.max()]:
        ctx = copy.deepcopy(memory) if arm != 5 or trust else Context()
        ctx.advance(a, frame)
        if not force(model, k, apply(b, 1, int(a)), -1, ctx, arm):
            return False
    return True


def case():
    e = json.loads((use / "results/swings.json").read_text())["better"]
    b, s = replay(8, [-1 if i == 64 else i for i in bytes.fromhex(e["prefix"])])
    b = {p: v * s for p, v in b.items()}
    result = []
    for k in range(3):
        model = Model(f"fit-{k}")
        ctx = Context()
        for stage, pos, played in [(0, b, 48), (1, apply(apply(b, 1, 48), -1, 49), 56)]:
            ms, z = observe(k, pos, 1)
            preds, frame, gate = model.decide(ctx, ms, z, len(pos) / 64)
            v = values(8, pos, 1, set(range(64)) - pos.keys())
            for i, a in enumerate(ms):
                result.append(
                    [
                        k,
                        stage,
                        coords(1 << int(a), 8)[0],
                        v[a],
                        int(gate),
                        *z[i, 1:],
                        *[p[i] for p in preds],
                    ]
                )
            ctx.advance(played, frame)
    table(
        "6077.csv",
        "history stage action wdl keep base mark_contribution repetition other1 other2 "
        + " ".join(names),
        result,
    )
    print("6077", flush=True)


def main():
    case()
    rng = random.Random(677501)
    positions = []
    paths = []
    while len(positions) < 64:
        path = game(8, rng, False)
        if not path:
            continue
        paths.append(path)
        b, s = replay(8, path)
        b = {a: c * s for a, c in b.items()}
        positions.append(b)
    store("roots.json", json.dumps(paths) + "\n")
    rows = []
    for j, b in enumerate(positions):
        v = max(values(8, b, 1, set(range(64)) - b.keys()).values())
        for k in range(3):
            model = Model(f"fit-{k}")
            result = (
                [int(force(model, k, b, 1, Context(), a)) for a in range(len(names))]
                if v == 1
                else [0] * len(names)
            )
            rows.append([j, k, v, *result])
    table("forced.csv", "root history value " + " ".join(names), rows)
    wins = np.array(rows).reshape(64, 3, -1)
    eligible = wins[:, :, 2] == 1
    base = wins[:, :, 4]
    summary = []
    for i, name in enumerate(names):
        current = wins[:, :, 3 + i]
        summary.append(
            [
                name,
                int(eligible.sum()),
                current.sum(),
                (current > base).sum(),
                (current < base).sum(),
                *interval(((current - base).mean(1) * 100).tolist()),
            ]
        )
    table(
        "conversion.csv",
        "arm winnable forced gains_vs_board losses_vs_board delta lo hi",
        summary,
    )
    print(summary)


if __name__ == "__main__":
    main()
