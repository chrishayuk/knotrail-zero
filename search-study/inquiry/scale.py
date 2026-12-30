"""A width-independent reconstruction plus external four-empty outcome assessment."""

from evidence import table, save
from queries import Questions, choose, names, Address, from_batch
from score import model
from learn import Context
from compare import interval
from portable import parent, codes, marks, terms, indices, holds, scores
from games import game, replay, capture
from late import values
from rounds import state
import random
import numpy as np


def features(b, n, k, seq, ms):
    cells = np.ones(n * n + 1, np.int8)
    cells[-1] = 0
    for a, c in b.items():
        cells[a] = 2 + (c < 0) + 2 * ((seq[-1] >> a) & 1)
    idx, m, w = parent(k, n)
    fired = (codes[cells[idx]] & m).all(2)
    prior = np.cumsum(fired[ms] * w, axis=1)[:, -1]
    g, v, i, c, j, d = terms(k, False)
    view = cells[indices(n)]
    f = len(b) / (n * n)
    active = np.array([True, f <= 0.5, f > 0.5, f <= 0.75, f > 0.75])[g]
    second = (holds[view[:, :, i], c] & ((j < 0) | holds[view[:, :, j], d])).sum(1) * (
        active * v / 8
    )
    base = np.cumsum(np.column_stack((prior, second[ms])), axis=1)[:, -1]
    return np.column_stack((fired, second != 0)), base, prior


def sample(n):
    rng = random.Random(683100 + n)
    paths = []
    boards = []
    fields = []
    by_fit = [[] for _ in range(3)]
    while len(paths) < 384:
        path = game(n, rng, False)
        if not path:
            continue
        raw, s = replay(n, path)
        b = {a: c * s for a, c in raw.items()}
        ms = np.array([p for p in range(n * n) if capture(b, n, p, 1)])
        if len(ms) < 2:
            continue
        paths.append(bytes(255 if a < 0 else a for a in path).hex())
        boards.append(state(b, 1))
        seq = marks(b, n)
        mats, base, prior = zip(*(features(b, n, k, seq, ms) for k in range(3)))
        fields.append(np.packbits(np.column_stack(mats).T, axis=1, bitorder="little"))
        # Only external assessments can see these values.
        val = values(n, b, 1, set(range(n * n)) - b.keys())
        assert sorted(val) == list(ms)
        for k, out in enumerate(by_fit):
            p = base[k]
            z = np.column_stack(
                (
                    p,
                    prior[k],
                    p - scores(k, n, b, 1, ms, 0),
                    p - scores(k, n, b, 1, ms, seq[min(len(seq) - 1, 1)]),
                    base[(k + 1) % 3],
                    base[(k + 2) % 3],
                )
            )
            ctx = Context()
            ctx.trace = np.zeros((n * n + 1, 13))
            ctx.acc = np.zeros_like(ctx.trace)
            pref = model(k).decide(ctx, ms, z, len(b) / (n * n))[0][1]
            u, v = np.argsort(-pref, kind="stable")[:2]
            out.append(
                (
                    ms[[u, v]],
                    pref[u] - pref[v],
                    z[u, [0, 4, 5]] >= z[v, [0, 4, 5]],
                    [val[ms[u]], val[ms[v]], max(val.values())],
                )
            )
    save(f"paths-{n}.txt", "".join(p + "\n" for p in paths))
    rows = []
    for k, records in enumerate(by_fit):
        m, g, h, y = map(np.array, zip(*records))
        q = Questions(n, n, m, np.array(fields), g, h)
        if n == 8:
            ref = from_batch(Address(k, boards))
            assert (
                np.array_equal(q.rows, ref.rows)
                and np.allclose(g, ref.gap)
                and np.array_equal(h, ref.heads)
            )
        rows.append(np.where(choose(q, "othello", k), y[:, 1], y[:, 0]))
    a = np.array(rows)
    original = a[:, 0]
    opt = y[:, 2]
    for name, x in zip(names, a.transpose(1, 0, 2), strict=True):
        diff = (x == opt).astype(int) - (original == opt)
        yield [
            n,
            name,
            x.size,
            (x == opt).sum(),
            (x > original).sum(),
            (x < original).sum(),
            *interval(diff.mean(0).tolist()),
        ]
    print(n, flush=True)


if __name__ == "__main__":
    table(
        "width.csv",
        "width arm n optimal better worse delta low high",
        [row for n in [8, 6, 10] for row in sample(n)],
    )
