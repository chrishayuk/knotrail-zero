"""Generic continuity experiment. Inputs are action ids and six current scores.
No game evaluator, move generator, exact labels or future state here.
"""

import numpy as np
from common import out, store, table
import json

lhs, rhs = np.triu_indices(6)
names = ["parent", "board", "carry", "slow", "gated", "release"]


class Context:
    def __init__(self):
        # Eligible action ids and the evidence of the last action actually used.
        self.trace = np.zeros((65, 13))
        self.acc = np.zeros_like(self.trace)
        self.chosen = np.zeros(6)

    def advance(self, a, frame):
        ms, z, leaders = frame
        self.trace.fill(0)
        self.trace[ms] = np.column_stack((z, leaders, np.ones(len(z))))
        self.acc *= 0.7
        self.acc += self.trace
        self.chosen = self.trace[a, :6].copy()

    def features(self, ms, z, phase):
        top = z.max(0)
        leaders = z == top
        signals = np.column_stack((z, leaders))
        board = np.column_stack(
            (signals, z[:, lhs] * z[:, rhs], signals * phase, signals * phase**2)
        )
        near = self.trace[ms]
        old = near[:, :6]
        past = self.acc[ms]
        # Keep prior proposals, contributions and the winning computation's evidence.
        carry = np.column_stack(
            (near, z * old, z * self.chosen, np.abs(z - old) * near[:, 12:])
        )
        slow = np.column_stack((past, z * past[:, :6]))
        # An extra board-only head of the same size, allowed nonlinear interactions.
        extra = np.column_stack(
            (
                z**3,
                signals * (phase > 0.5),
                signals * (phase > 0.75),
                z[:, 0] * phase**3,
            )
        )
        route = np.array(
            [
                1.0,
                phase,
                len(ms) / 16,
                near[:, 12].mean(),
                near[:, 6].max(),
                np.abs(z - old).mean(),
                np.abs(self.chosen).mean(),
                z[:, 0].std(),
                (old[:, 0] * z[:, 0]).mean(),
                np.abs(z - self.chosen).mean(),
            ]
        )
        return (board, extra, carry, slow, route), (ms, z, leaders)


def assemble(games):
    arrays = [[] for _ in range(7)]
    for game, turn, ms, scores, fill, t, actual in games:
        if turn == 0:
            ctx = [Context(), Context()]
        memory = ctx[turn % 2]
        if not len(ms):
            ctx[turn % 2] = Context()
            continue
        blocks, frame = memory.features(ms, scores, fill)
        if len(ms) > 1:
            for group, values in zip(arrays, [*blocks, t, game], strict=True):
                group.append(values)
        memory.advance(actual, frame)
    board, extra, carry, slow = [np.vstack(a) for a in arrays[:4]]
    route = np.array(arrays[4])
    y = np.concatenate(arrays[5])
    g = np.array(arrays[6])
    sizes = np.array(list(map(len, arrays[5])))
    assert set(g) == set(range(128)) and (np.diff(g) >= 0).all()
    return (board, extra, carry, slow), route, y, g, sizes


def train(games, tag):
    blocks, route, y, g, sizes = assemble(games)
    group = np.repeat(np.arange(len(g)), sizes)
    starts = np.cumsum(sizes) - sizes
    fit = g < 80
    tune = (g >= 80) & (g < 96)
    valid = g >= 96
    cut = sizes[fit].sum()
    assert np.allclose(np.add.reduceat(y, starts), 1.0)

    def loss(z):
        a = z - np.maximum.reduceat(z, starts)[group]
        return np.log(np.add.reduceat(np.exp(a), starts)) - np.add.reduceat(
            a * y, starts
        )

    def reg(x, offset):
        # Fixed-budget Newton steps with diagonal damping, dense curvature.
        train = x[:cut]
        start = starts[fit]
        ids = group[:cut]
        weights = np.zeros(train.shape[1])
        penalty = 3.0
        for _ in range(9):
            z = offset[:cut] + train @ weights
            q = np.exp(z - np.maximum.reduceat(z, start)[ids])
            q /= np.add.reduceat(q, start)[ids]
            grad = train.T @ (y[:cut] - q) - penalty * weights
            mean = np.add.reduceat(train * q[:, None], start, axis=0)
            h = (train.T * q) @ train - mean.T @ mean + penalty * np.eye(len(grad))
            weights += np.linalg.solve(h, grad)
        return weights

    board, extra, carry, slow = blocks
    parent = board[:, 0]
    # The stronger baseline can also change the importance of the frozen scorer.
    offset = parent
    w = reg(board, offset)
    basic = offset + board @ w
    # Both residuals have equal dimension and training observations.
    e = reg(extra, basic)
    static = basic + extra @ e
    short = reg(carry, static)
    last = static + carry @ short
    deep = reg(slow, last)
    rolling = last + slow @ deep
    # Fit the trust gate on separate trajectories. It never sees their test scores.
    advantage = loss(static) - loss(rolling)
    r = route[tune]
    gate = np.linalg.solve(r.T @ r + 0.1 * np.eye(r.shape[1]), r.T @ advantage[tune])
    predicted = route @ gate
    keep = predicted > 0
    gated = np.where(keep[group], rolling, static)
    assert np.isfinite(gated).all()
    model = dict(
        w=w.tolist(),
        extra=e.tolist(),
        short=short.tolist(),
        deep=deep.tolist(),
        gate=gate.tolist(),
    )
    store(f"{tag}.json", json.dumps(model, indent=1) + "\n")
    rows = []
    for title, z in zip(
        ["parent", "basic", "board", "carry", "slow", "gated"],
        [parent, basic, static, last, rolling, gated],
        strict=True,
    ):
        top = z == np.maximum.reduceat(z, starts)[group]
        agreement = np.add.reduceat(
            top * (y == np.maximum.reduceat(y, starts)[group]), starts
        ) / np.add.reduceat(top.astype(int), starts)
        change = (
            np.add.reduceat(
                (top != (static == np.maximum.reduceat(static, starts)[group])).astype(
                    int
                ),
                starts,
            )
            > 0
        )
        rows.append(
            [
                title,
                int(sum(valid)),
                loss(z)[valid].mean(),
                agreement[valid].mean(),
                change[valid].mean(),
                keep[valid].mean(),
            ]
        )
    table(f"{tag}.csv", "arm validation loss agreement change_vs_board gate_keep", rows)
    print(tag, rows[2], rows[-1], flush=True)
    return model


class Model:
    def __init__(self, tag):
        for name, v in json.loads((out / f"{tag}.json").read_text()).items():
            setattr(self, name, np.array(v))

    def decide(self, memory, ms, z, phase):
        (board, extra, carry, slow, route), frame = memory.features(ms, z, phase)
        static = z[:, 0] + board @ self.w + extra @ self.extra
        last = static + carry @ self.short
        rolling = last + slow @ self.deep
        trust = route @ self.gate > 0
        return (
            (
                z[:, 0],
                static,
                last,
                rolling,
                rolling if trust else static,
                rolling if trust else static,
            ),
            frame,
            trust,
        )
