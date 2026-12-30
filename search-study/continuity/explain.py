"""Replay the 6077 fork and store the replies for each branch."""

import json
import copy
import numpy as np
from common import use, out, table
from convert import observe, choices, apply, coords, replay
from forecast import Plan
from learn import Model, Context, names


def proof(k, arm, b, first=None):
    model = Model(f"fit-{k}")
    u = np.array(json.loads((out / f"plan-{k}.json").read_text())["readout"])

    def visit(board, s, ctx, p, path):
        ops = choices(board, s)
        if not ops:
            if not choices(board, -s):
                return sum(board.values()), path
            return visit(
                board,
                -s,
                Context() if s == 1 else ctx,
                Plan(k) if s == 1 else p,
                path + ["pass"],
            )
        if s == 1:
            ms, z = observe(k, board, 1)
            pred, frame, trust = model.decide(ctx, ms, z, len(board) / 64)
            r = (
                pred[arm]
                if arm < 6
                else pred[1] + p.inputs(ms, z, len(board) / 64, pred[1]) @ u
            )
            ops = [int(a) for a in ms[r == r.max()]]
            if first is not None and not path:
                ops = [first]
        answers = []
        for a in ops:
            m, q = ctx, p
            if s == 1:
                m = Context() if arm == 5 and not trust else copy.deepcopy(ctx)
                m.advance(a, frame)
                q = copy.deepcopy(p)
                q.save(ms, z, len(board) / 64, a)
            answers.append(
                visit(apply(board, s, a), -s, m, q, path + [coords(1 << a, 8)[0]])
            )
        return min(answers)

    return visit(b, 1, Context(), Plan(k), [])


def main():
    e = json.loads((use / "results/swings.json").read_text())["better"]
    b, s = replay(8, [-1 if a == 64 else a for a in bytes.fromhex(e["prefix"])])
    b = {p: c * s for p, c in b.items()}
    rows = []
    for k in range(3):
        for i, name in enumerate(names + ["plan"]):
            for a in [None, 48, 57]:
                margin, path = proof(k, i, b, a)
                rows.append(
                    [
                        k,
                        name,
                        "own" if a is None else coords(1 << a, 8)[0],
                        margin,
                        " ".join(path),
                    ]
                )
    table("lines.csv", "k arm first worst_margin continuation", rows)
    paths = json.loads((out / "roots.json").read_text())
    results = []
    for j, path in enumerate(paths):
        b, s = replay(8, path)
        b = {p: c * s for p, c in b.items()}
        for k in range(3):
            values = [proof(k, arm, b)[0] for arm in [1, 6]]
            results.append([j, k, *values])
    table("plan_conversion.csv", "j k board_margin plan_margin", results)
    a = np.array(results)[:, 2:] > 0
    print(a.sum(0), (a[:, 1] > a[:, 0]).sum(), (a[:, 0] > a[:, 1]).sum())


if __name__ == "__main__":
    main()
