"""Sparse score corrections using only autonomous rollout visits."""

import gzip
import itertools
import json
import subprocess
from functools import lru_cache
import numpy as np
from base import out, store, table, lab

sites = [(0, 1), (1, 1), (0, 2), (1, 2), (2, 2), (0, 3), (1, 3), (0, 4)]
pairs = list(itertools.combinations(range(len(sites)), 2))
vocab = [(i, c, -1, 0) for i in range(len(sites)) for c in range(6)] + [
    (i, c, j, d) for i, j in pairs for c in range(6) for d in range(6)
]
marked = np.array([max(c, d) >= 4 for i, c, j, d in vocab])


@lru_cache(None)
def indices(n):
    def at(a, y, x):
        r, c = divmod(a, n)
        return (r + y) * n + c + x if 0 <= r + y < n and 0 <= c + x < n else n * n

    return np.array(
        [
            [
                [
                    at(a, sy * (x if swap else y), sx * (y if swap else x))
                    for y, x in sites
                ]
                for sy, sx, swap in itertools.product((-1, 1), (-1, 1), (0, 1))
            ]
            for a in range(n * n)
        ]
    )


def data(k):
    raw = gzip.decompress((out / f"train-{k}.gz").read_bytes())
    raw = b"\n".join(line for line in raw.splitlines() if len(line.split()) >= 8)
    enc = subprocess.check_output(
        [lab / "port/play", "encode", str(k)], input=raw
    ).splitlines()
    boards = []
    examples = []
    for line, e in zip(raw.splitlines(), enc, strict=True):
        game, _, a, b, *mv = map(int, line.split())
        assert len(mv) >= 4
        m, *z = e.split()
        m = int(m)
        assert sum(mv[1::2]) == 511 and game < 128
        boards.append(
            [
                (1 + ((a >> i) & 1) + 2 * ((b >> i) & 1)) + 2 * ((m >> i) & 1)
                for i in range(64)
            ]
            + [0]
        )
        for p, count, prior in zip(mv[::2], mv[1::2], z, strict=True):
            examples.append(
                (
                    len(boards) - 1,
                    p,
                    count / 511,
                    float(prior),
                    game,
                    (a | b).bit_count(),
                )
            )
    g, p, t, z, game, occ = np.array(examples).T
    g = g.astype(int)
    code = np.array(boards, np.uint8)[g[:, None, None], indices(8)[p.astype(int)]]
    hot = [
        (
            (q[:, :, None] == np.arange(6))
            | ((q[:, :, None] >= 4) & (q[:, :, None] - 2 == np.arange(6)))
        ).astype(np.int8)
        for q in code.transpose(2, 0, 1)
    ]
    X = np.empty((len(g), len(vocab)), np.float32)
    j = 0
    for h in hot:
        X[:, j : j + 6] = h.sum(1)
        j += 6
    for a, b in pairs:
        X[:, j : j + 36] = (hot[a].transpose(0, 2, 1) @ hot[b]).reshape(-1, 36)
        j += 36
    X /= 8
    return X, g, t, z, game, occ


def train(data, style):
    X, g, t, z, game, occ = data
    starts = np.flatnonzero(np.diff(g, prepend=-1))
    count = np.bincount(g)
    split = np.count_nonzero(game < 96)
    assert game[split] == 96 and game[:split].max() == 95
    uniform = 1 / count[g]

    def loss(logits):
        v = logits - np.maximum.reduceat(logits, starts)[g]
        mass = np.exp(v)
        den = np.add.reduceat(mass, starts)[g]
        ce = t * (np.log(den) - v)
        return (
            mass / den,
            float(ce[:split].sum() / sum(game[starts] < 96)),
            float(ce[split:].sum() / sum(game[starts] >= 96)),
        )

    gates = [np.ones(len(g), bool)]
    if style in ("routed", "plain_routed"):
        gates.extend([occ <= 32, occ > 32, occ <= 48, occ > 48])
    trainX = X[:split]
    # Second moments approximate the diagonal curvature. Gate on observed fill only.
    energy = np.stack(
        [
            (uniform[:split] * gate[:split]).astype("f") @ (trainX**2) + 3
            for gate in gates
        ]
    )
    w = {}
    logits = z.copy()
    curve = []
    best = None
    for step in range(49):
        prob, tr, va = loss(logits)
        curve.append([step, tr, va])
        if best is None or va < best[0]:
            best = (va, step, tr, w.copy())
        if step == 48:
            break
        grad = np.stack(
            [
                ((t[:split] - prob[:split]) * gate[:split]).astype("f") @ trainX
                for gate in gates
            ]
        )
        if style in ("plain", "plain_routed") or (style == "late" and step < 24):
            grad[:, marked] = 0
        if style == "late" and step >= 24:
            grad[:, ~marked] = 0
        idx = np.argmax(grad**2 / energy)
        r, i = map(int, np.unravel_index(idx, grad.shape))
        update = float(np.clip(0.85 * grad[r, i] / energy[r, i], -1, 1))
        w[r, i] = w.get((r, i), 0) + update
        logits += update * X[:, i] * gates[r]
    va, step, tr, w = best
    rules = [[r, round(v, 7), *vocab[i]] for (r, i), v in w.items()]
    return (
        [style, step, tr, va, len(w), sum(int(marked[i]) for r, i in w)],
        rules,
        curve,
    )


def main():
    rows = []
    curves = []
    for k in range(3):
        d = data(k)
        choices = {}
        for style in ["plain", "joint", "late", "routed"]:
            row, rules, curve = train(d, style)
            print(k, row, flush=True)
            rows.append([k, *row])
            curves.extend([[k, style, *r] for r in curve])
            choices[style] = (row[3], rules)
        selected = min(["joint", "late", "routed"], key=lambda j: choices[j][0])
        store(
            f"fit-{k}.json",
            json.dumps(
                dict(selected=selected, models={j: v[1] for j, v in choices.items()}),
                indent=1,
            )
            + "\n",
        )
        store(
            f"policy-{k}.txt",
            "".join(
                " ".join(map(str, [arm, *rule])) + "\n"
                for arm, j in enumerate(["plain", selected])
                for rule in choices[j][1]
            ),
        )
        del d
    table("fits.csv", "k model steps train validation terms mark_terms", rows)
    table("curves.csv", "k model steps train validation", curves)


if __name__ == "__main__":
    main()
