"""Validate training order, independence, replay scores and intervention boundaries."""

import numpy as np
from common import read, out, table
from convert import observe, apply
from games import initial, capture
from learn import Model, Context
from train import records
from transfer import bit
from compare import interval
from tournament import games, generate


def verify():
    for k in range(3):
        n = 0
        samples = sorted(
            [list(map(int, row.split())) for row in read(out / f"teach-{k}.gz")],
            key=lambda r: (r[0], r[1], r[4] != 64),
        )
        for line, turn in zip(samples, records(k), strict=True):
            game, t, ms, z, f, y, a = turn
            if not t:
                b = initial(8)
                n += 1
            side = (-1) ** t
            assert line[2:4] == [bit(i for i in b if b[i] == c) for c in [side, -side]]
            assert abs(y.sum() - 1) < 1e-12
            if a == 64:
                assert not any(capture(b, 8, i, side) for i in range(64))
            else:
                b = apply(b, side, a)
        assert n == 128
        print("ordered", k, n, flush=True)
        model = Model(f"fit-{k}")
        for repeat, file in [(False, "matches"), (True, "strong")]:
            take = {j: s for j, s in generate(repeat).items() if j < 2}
            actual = games(k, take, repeat).decode().splitlines()
            prior = [
                line
                for line in read(out / f"{file}-{k}.gz")
                if int(line.split()[0]) < 2
            ]
            assert actual == prior
            seen = 0
            for row in prior:
                j, arm, seat, z, path, *_ = row.split()
                b = initial(8)
                ctx = Context()
                for t, a in enumerate(bytes.fromhex(path)):
                    side = (-1) ** t
                    if t >= 16 and int(seat) == t % 2 and a != 64:
                        ms, scores = observe(k, b, side)
                        pred, frame, trust = model.decide(ctx, ms, scores, len(b) / 64)
                        # Clearing prior observations must recover the board-only action scores.
                        reset = model.decide(Context(), ms, scores, len(b) / 64)[0]
                        assert all(np.array_equal(v, pred[1]) for v in reset[1:])
                        if int(arm) < 6:
                            assert a in ms[pred[int(arm)] == max(pred[int(arm)])]
                        if int(arm) == 5 and not trust:
                            ctx = Context()
                        ctx.advance(a, frame)
                        seen += 1
                    elif t >= 16 and t % 2 == int(seat):
                        ctx = Context()
                    if a != 64:
                        b = apply(b, side, a)
            print("replayed", k, file, len(prior), seen, flush=True)
    summary = []
    for name in ["matches", "strong"]:
        rows = np.loadtxt(out / f"{name}-cases.csv", delimiter=",", skiprows=1)
        groups = np.unique(rows[:, 1])

        def counts(a):
            return np.array(
                [
                    rows[(rows[:, 1] == j) & (rows[:, 3] == a), 4:6].sum(0)
                    for j in groups
                ]
            )

        def adjust(a):
            n, r = counts(a).T
            return (r - n * r.sum() / n.sum()) / n.mean()

        n1, r1 = counts(1).sum(0)
        n2, r2 = counts(4).sum(0)
        diff = (r2 / n2 - r1 / n1) * 100
        width = interval(((adjust(4) - adjust(1)) * 100).tolist())[2]
        summary.append([name, n1, r1, n2, r2, diff, diff - width, diff + width])
    table(
        "rates.csv",
        "panel board_cases board_lost gated_cases gated_lost change_pp lo hi",
        summary,
    )
    a = np.loadtxt(out / "forced.csv", skiprows=1, delimiter=",")
    other = np.loadtxt(out / "plan_conversion.csv", skiprows=1, delimiter=",")
    assert np.array_equal(other[:, :2], a[:, :2]) and np.array_equal(
        other[:, 2] > 0, a[:, 4]
    )
    print("passed")


if __name__ == "__main__":
    verify()
