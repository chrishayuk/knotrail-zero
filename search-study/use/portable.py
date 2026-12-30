"""Independent width-parametric evaluator of the frozen scorers."""

from functools import lru_cache
import json
import gzip
import numpy as np
from base import util, out
from fit import indices
from verify import policy
from assess import levels
from transfer import bit, offsets, outside
from wider import infer_bits
from loop import closure

rules = levels()[0]["2048"]["links"]


def marks(b, n):
    """Compute available rays with bit shifts instead of per-pair enumeration."""
    full = (1 << (n * n)) - 1
    both = bit(b)
    first = bit(p for p in b if b[p] == 1)
    other = both ^ first

    def shift(x, dy, dx):
        d = dy * n + dx
        return ((x >> d) if d > 0 else (x << -d)) & (full ^ outside(n, dy, dx))

    possible = []
    for y, x, *_ in rules:
        m = full ^ both
        seen = 0
        while m:
            m = shift(m, y, x)
            seen |= m
        possible.append(seen)
    masks = []
    for y, x in offsets:
        off = outside(n, y, x)
        same = (first & shift(first, y, x)) | (other & shift(other, y, x))
        present = shift(both, y, x)
        masks.append((off, full & ~(off | present), same, present ^ same))

    def derive(mark):
        candidates = possible.copy()
        for j, ((y, x), (off, blank, same, enemy)) in enumerate(zip(offsets, masks)):
            m = shift(mark, y, x)
            states = [off, blank, same & ~m, enemy & ~m, same & m, enemy & m]
            for i, row in enumerate(rules):
                accept = row[j + 2]
                if accept != 63:
                    candidates[i] &= sum(
                        q for t, q in enumerate(states) if accept & (1 << t)
                    )
        new = both
        for v in candidates:
            new &= ~v
        return new

    return closure(0, derive, both)


@lru_cache(None)
def parent(k, n):
    original = policy(util.iv / f"results/{671104 + k}/4-1.policy")
    depth = max(len(v) for w, v in original)
    idx = np.full((n * n, len(original), depth), n * n, int)
    masks = np.full((len(original), depth), 15, np.int8)
    for j, (_, cells) in enumerate(original):
        for h, (dy, dx, m) in enumerate(cells):
            masks[j, h] = m
            for a in range(n * n):
                y, x = divmod(a, n)
                if 0 <= y + dy < n and 0 <= x + dx < n:
                    idx[a, j, h] = a + n * dy + dx
    return idx, masks, np.array([w for w, _ in original])


@lru_cache(None)
def terms(k, plain):
    f = json.loads((out / f"fit-{k}.json").read_text())
    r = f["models"]["plain" if plain else f["selected"]]
    g, w, i, c, j, d = np.array(r).T
    return g.astype(int), w, i.astype(int), c.astype(int), j.astype(int), d.astype(int)


codes = np.array([8, 1, 2, 4, 2, 4], np.int8)
holds = np.array(
    [[x == y or (x >= 4 and x - 2 == y) for y in range(6)] for x in range(6)]
)


def scores(k, n, b, side, moves, mask, plain=False):
    board = np.ones(n * n + 1, dtype=np.int8)
    board[-1] = 0
    for p, s in b.items():
        board[p] = 2 + (s != side) + 2 * ((mask >> p) & 1)
    idx, m, w = parent(k, n)
    fired = (codes[board[idx[moves]]] & m).all(axis=2)
    # Preserve ordered floating point accumulation for exact ties.
    base = np.cumsum(fired * w, axis=1)[:, -1]
    g, v, i, c, j, d = terms(k, plain)
    assert not plain or mask == 0
    extent = len(b) / (n * n)
    active = np.array(
        [True, extent <= 0.5, extent > 0.5, extent <= 0.75, extent > 0.75]
    )[g]
    view = board[indices(n)[moves]]
    times = (holds[view[:, :, i], c] & ((j < 0) | holds[view[:, :, j], d])).sum(1)
    return np.cumsum(np.column_stack((base, times * (active * v / 8))), axis=1)[:, -1]


def parity():
    seen = 0
    for k in range(3):
        with gzip.open(out / f"games-{k}.gz", "rt") as fp:
            for row in fp:
                if not row.startswith("probe,"):
                    continue
                _, key, seat, t, a, b, m, z = row.split(",")
                a, b, m = map(int, [a, b, m])
                board = {
                    i: 1 if a >> i & 1 else -1 for i in range(64) if (a | b) >> i & 1
                }
                from games import capture

                moves = [i for i in range(64) if capture(board, 8, i, 1)]
                seq = marks(board, 8)
                assert seq == infer_bits(board, 8, rules) and seq[-1] == m
                actual = scores(k, 8, board, 1, moves, m)
                assert np.array_equal(actual, np.fromstring(z, sep=" ")), (
                    k,
                    key,
                    seat,
                    t,
                    actual,
                    z,
                )
                seen += 1
    assert seen > 400
    print(seen, "probes matched")


if __name__ == "__main__":
    parity()
