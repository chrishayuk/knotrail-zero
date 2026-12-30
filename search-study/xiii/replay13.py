"""Independent Python replay of term scores, all 38 inputs, policy and consequences."""

from functools import lru_cache
from pathlib import Path
from learn13 import read, out, cpu, receipt
from audit12 import c4_moves, lines

terms = []
for line in (
    Path("results/route/players/101-100-joint.zero").read_text().splitlines()[1:]
):
    word, w, _, *ps = line.split()
    assert word == "move-term"
    terms.append((float(w), [tuple(map(int, p.split(","))) for p in ps]))
models = read(out / "c-learn.gz")["models"]
wins = [sum(1 << p for p in row) for row in lines]


def won(b):
    return any(b & v == v for v in wins)


def xy(p, dy, dx):
    x = p % 8 + dx
    y = p // 8 + dy
    return 1 << (8 * y + x) if 0 <= x < 7 and 0 <= y < 6 else 0


# For each destination, assemble all terms in parallel by removing
# incompatible literals. Then sum only the survivors in file order.
@lru_cache(None)
def literals(p):
    possible = (1 << len(terms)) - 1
    cond = {}
    for i, (_, ps) in enumerate(terms):
        for dy, dx, m in ps:
            bit = xy(p, dy, dx)
            if bit:
                active = cond.setdefault(bit, [-1] * 3)
                for k in range(3):
                    if not (m & (1 << k)):
                        active[k] &= ~(1 << i)
            elif not m & 8:
                possible &= ~(1 << i)
    return possible, list(cond.items())


def evaluate(a, b, p):
    v, conds = literals(p)
    for bit, mask in conds:
        v &= mask[1 if a & bit else 2 if b & bit else 0]
    low = high = group = 0.0
    while v:
        i = (v & -v).bit_length() - 1
        w = terms[i][0]
        if i != 176:
            low += w
            if i < len(terms) // 2:
                group += w
        high += w
        v &= v - 1
    return low, high, group


def vector(a, b, options, rows, x, y):
    u, v, h = rows[x]
    r, s, j = rows[y]
    n = len(rows)
    gap = u - r
    f = [
        (a | b).bit_count(),
        n,
        sum(l != m for l, m, _ in rows.values()),
        gap,
        s - v,
        gap / (gap + (s - v)),
        v - u,
        s - r,
        h - j,
        gap - (h - j),
        abs(h - j) + abs(gap - (h - j)),
        h,
        j,
        u - h,
        r - j,
    ]
    for key, move in [(0, y), (1, x), (2, x), (2, y), (3, x), (3, y)]:

        def rank(m):
            l, high, g = rows[m]
            return (l, high, g, l - g)[key]

        f.append(sum(rank(m) > rank(move) for m in rows) / n)
    f.append(f[0] / 42)
    for radius in (1, 2):
        for diagonal in (False, True):
            counts = [0] * 4
            for sign, p in [(-1, options[x]), (1, options[y])]:
                for dy in (-radius, 0, radius):
                    for dx in (-radius, 0, radius):
                        if not (dx or dy) or bool(dx and dy) != diagonal:
                            continue
                        q = xy(p, dy, dx)
                        counts[
                            3 if not q else 1 if q & a else 2 if q & b else 0
                        ] += sign
            f += counts
    return f


def leaf(t, f):
    if "col" not in t:
        return t["value"]
    return leaf(t["right"] if f[t["col"]] > t["threshold"] else t["left"], f)


@lru_cache(32768)
def policy(a, b):
    moves = c4_moves(a, b)
    if len(moves) == 1:
        return (next(iter(moves)),) * 2
    rows = {m: evaluate(a, b, p) for m, p in moves.items()}
    x = max(rows, key=lambda m: rows[m][0])
    y = max(rows, key=lambda m: rows[m][1])
    if x == y:
        return x, x
    f = vector(a, b, moves, rows, x, y)
    v = sum(sum(leaf(t, f) for t in r["expanded"]) / len(r["expanded"]) for r in models)
    return x, y if v > 0 else x


def play(a, b, m):
    return b, a | (1 << c4_moves(a, b)[m])


def verify(a, b, k):
    p, q = play(a, b, policy(a, b)[k])
    if won(q):
        return True
    opts = c4_moves(p, q)
    return bool(opts) and all(
        not won(p | (1 << r))
        and (p | q).bit_count() < 41
        and verify(q, p | (1 << r), k)
        for r in opts.values()
    )


def game(a, b, ours):
    while (a | b).bit_count() < 42:
        a, b = play(a, b, policy(a, b)[int(ours)])
        if won(b):
            return 2 if ours else 0
        ours = not ours
    return 1


def main():
    t = cpu()
    rows = read(out / "c-2-input.gz")
    data = read(out / "c-2-out.gz")
    for g in ("roots", "challenge", "games"):
        for i, (a, b, path) in enumerate(rows[g]):
            u = v = 0
            for m in bytes.fromhex(path):
                u, v = play(u, v, m)
            assert (a, b) == (u, v)
            if g == "games":
                assert game(a, b, True) + game(a, b, False) == data[g][i][7], (g, i)
            else:
                row = data[g]["proof"][i]
                for k, j in enumerate([1, 8]):
                    assert (
                        policy(a, b)[k] == row[j][0] and verify(a, b, k) == row[j][2]
                    ), (g, i, k)
        print(g, len(rows[g]), "matched", flush=True)
    receipt("replay", cpu() - t)


if __name__ == "__main__":
    main()
