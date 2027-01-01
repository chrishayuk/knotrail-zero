"""VALUE channel observations only. Outcome access is confined to the fitting functions."""

from lab import g, out, load, offers, coarse, gains
import numpy as np
from itertools import combinations
from functools import lru_cache

shapes = [(0, 0), (0, 1), (1, 1), (0, 2), (1, 2), (2, 2), (0, 3), (1, 3), (0, 4)]


@lru_cache
def sites(move, i):
    u, v = shapes[i]
    return sorted(
        {
            move + 8 * y + x
            for a, b in [(u, v), (v, u)]
            for x in (a, -a)
            for y in (b, -b)
            if 0 <= move % 8 + x < 8 and 0 <= move // 8 + y < 8
        }
    )


def vocabulary(z):
    fields = np.asarray(z[4], dtype=np.uint64)
    assert len(fields) == 254
    matrix = np.unpackbits(
        fields.astype("<u8").view(np.uint8), bitorder="little"
    ).reshape(254, 64)
    a, b = z[2]
    pairs = []
    for i in range(len(shapes)):
        x = matrix[:, sites(a, i)].sum(axis=1)
        y = matrix[:, sites(b, i)].sum(axis=1)
        pairs.extend([x > y, y > x])
    return np.concatenate(pairs)


def values(z, program):
    a, b = z[2]
    bits = []
    for op, i, j, k in program:
        if op == "read":
            u, v = (a, b) if j == 0 else (b, a)
            mask = z[4][k]
            value = sum((mask >> p) & 1 for p in sites(u, i)) > sum(
                (mask >> p) & 1 for p in sites(v, i)
            )
        elif op == "and":
            value = bits[i] & bits[j]
        else:
            assert op == "xor"
            value = bits[i] ^ bits[j]
        bits.append(int(value))
    return bits


def compose(x):
    keys = [
        (op, i, j, -1) for op in ("and", "xor") for i, j in combinations(range(8), 2)
    ]
    y = np.column_stack(
        [
            x[:, i] & x[:, j] if op == "and" else x[:, i] ^ x[:, j]
            for op, i, j, _ in keys
        ]
    )
    return keys, y


def select(x, target, take, prior=(), random=None):
    n = x.sum(axis=0)
    good = (n >= 8) & (len(x) - n >= 8)
    scale = np.sqrt(np.maximum(1, n * (len(x) - n)))
    merit = np.abs(target @ x) / scale
    order = (
        np.argsort(-merit, kind="stable")
        if random is None
        else random.permutation(len(n))
    )
    picked = []
    seen = set(prior)
    for j in order:
        if not good[j]:
            continue
        signature = x[:, j].tobytes()
        if signature in seen:
            continue
        seen.add(signature)
        picked.append(int(j))
        if len(picked) == take:
            break
    assert len(picked) == take
    return picked, [float(merit[j]) for j in picked]


def discover(panel, h):
    samples = [z for _, _, z in offers(panel)]
    cells = np.array([sum(v << j for j, v in enumerate(coarse(z))) for z in samples])
    target = np.array([np.mean(gains(z)[1:]) for z in samples])
    all_x = np.stack([vocabulary(z) for z in samples])
    book = {}
    for mode in ("learned", "flat", "centre", "random", "sham"):
        y = target.copy()
        rng = np.random.default_rng(7870000 + h)
        if mode == "sham":
            # Exchange whole two-seat streams before conditioning, within availability pattern.
            ids = {}
            for j, (r, _, _) in enumerate(offers(panel)):
                ids.setdefault(r, []).append(j)
            for size in (1, 2):
                subset = [row for row in ids.values() if len(row) == size]
                if subset:
                    take = np.asarray(subset)
                    y[take] = target[rng.permutation(take, axis=0)]
        for c in np.unique(cells):
            mask = cells == c
            y[mask] -= y[mask].mean()
        x = all_x[:, :508] if mode == "centre" else all_x
        grow = mode not in ("flat", "centre")
        random = rng if mode == "random" else None
        ids, merit = select(x, y, 8 if grow else 12, random=random)
        prog = [("read", j // 508, j // 254 % 2, j % 254) for j in ids]
        actual = x[:, ids]
        if grow:
            keys, more = compose(actual)
            chosen, scores = select(more, y, 4, [v.tobytes() for v in actual.T], random)
            prog += [keys[j] for j in chosen]
            merit += scores
            actual = np.column_stack([actual, more[:, chosen]])
        assert np.array_equal(actual, [values(z, prog) for z in samples])
        book[mode] = dict(program=prog, merit=merit, examined=x.shape[1] + 56 * grow)
    return book


if __name__ == "__main__":
    for h in range(8):
        p = load("discovery", h)
        book = discover(p, h)
        g.write(out / f"book{h}.json", dict(panel=g.digest(p), methods=book))
        print(h, book["learned"]["program"][:2])
