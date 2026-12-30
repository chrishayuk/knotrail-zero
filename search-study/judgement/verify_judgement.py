"""Independent path, firing, raw-value, readout, and nested-game checks."""

from journal import lines, out, table, binary
from score import Batch, order, atoms, raw, model, fitted
from rounds import state
from learn import Context
from games import capture, initial
from compare import sym, options, flipped
from portable import parent, terms, marks, indices, holds, codes
from inspect_pair import witness, pair
import numpy as np
import json


def board(pos):
    x, y = pos
    assert not x & y
    return {i: 1 if x >> i & 1 else -1 for i in range(64) if (x | y) >> i & 1}


def contributions(b, ms, k):
    cells = np.ones(65, np.int8)
    cells[64] = 0
    marked = marks(b, 8)[-1]
    for a, c in b.items():
        cells[a] = 2 + (c < 0) + 2 * ((marked >> a) & 1)
    idx, tests, w = parent(k, 8)
    first = (codes[cells[idx[ms]]] & tests).all(2) * w
    g, v, i, c, j, d = terms(k, False)
    view = cells[indices(8)[ms]]
    n = len(b)
    active = np.array([True, n <= 32, n > 32, n <= 48, n > 48])[g]
    second = (holds[view[:, :, i], c] & ((j < 0) | holds[view[:, :, j], d])).sum(1) * (
        active * v / 8
    )
    return np.hstack((first, second))


def verify(k, pos):
    batch = Batch(k, pos)
    old = np.fromstring(binary("engine", k, raw(pos)), sep=" ").reshape(-1, 7)
    assert np.array_equal(old[:, 0], batch.moves) and np.array_equal(
        old[:, 1:], batch.z
    )
    for v, sl in zip(pos, batch.slices(), strict=True):
        b = board(v)
        ms = batch.moves[sl]
        assert ms.tolist() == options(b, 1)
        mat = []
        for i in range(3):
            w = contributions(b, ms, i)
            assert np.array_equal(
                np.cumsum(w, axis=1)[:, -1], batch.z[sl, [0, 4, 5][(i - k) % 3]]
            )
            mat.append(w)
        assert np.array_equal(batch.flags[sl, :-1], np.column_stack(mat)[:, order] != 0)
        z = model(k).decide(Context(), ms, batch.z[sl], len(b) / 64)[0][1]
        assert np.allclose(batch.base[sl], z, rtol=0, atol=1e-12)
        assert np.array_equal(z == z.max(), batch.base[sl] == batch.base[sl].max())
    for rules, weights in fitted(k):
        assert len(rules) == len(weights) == len(set(map(tuple, rules))) == 24
        z = batch.base.copy()
        for (i, j, c), w in zip(rules, weights, strict=True):
            z += w * batch.flags[:, i] * batch.flags[:, j] * batch.context[:, c]
        assert np.allclose(z, batch.logits((rules, weights)))
    return len(pos), len(batch.moves)


def cases():
    data = json.loads((out / "counterexample.json").read_text())
    pairs = []
    analysis = []
    for case in data:
        b = initial(8)
        s = 1
        for a in bytes.fromhex(case["path"]):
            if a == 64:
                assert not options(b, s) and options(b, -s)
            else:
                inv = flipped(b, s, a)
                assert inv and sorted(inv) == sorted(capture(b, 8, a, s))
                b.update(dict.fromkeys([a, *inv], s))
            s = -s
        b = {i: c * s for i, c in b.items()}
        assert options(b, 1) == [56, 57]

        def solve(current, side):
            legal = options(current, side)
            if not legal:
                if not options(current, -side):
                    return sum(current.values())
                return solve(current, -side)
            return (max if side == 1 else min)(place(current, side, m) for m in legal)

        def place(current, side, m):
            return solve(
                current | dict.fromkeys([m, *flipped(current, side, m)], side), -side
            )

        assert [place(b, 1, m) for m in [56, 57]] == case["margins"]
        pairs.append(state(b, 1))
        ms = np.array([56, 57])
        analysis.append(np.column_stack([contributions(b, ms, k) for k in range(3)]))
    assert np.array_equal(analysis[0], analysis[1])
    assert len(atoms) == 254
    assert (analysis[0][:, order[pair]] > 0).tolist() == [[True, True], [False, False]]
    table(
        "shared_terms.csv",
        "source family idx A8 B8",
        [[*key, *v] for key, v in zip(atoms, analysis[0].T, strict=True)],
    )
    return pairs


def main():
    pairs = cases()
    assert len(set(pairs)) == 2
    keyset = {sym(*pos) for pos in pairs + [state(b, 1) for b in witness()]}
    metrics = []
    for k in range(3):
        rows = lines(f"experience-{k}.gz")
        feed = [tuple(map(int, r.split()[2:4])) for r in rows]
        assert not any(
            sym(a, b) in keyset for a, b in feed if (a | b).bit_count() >= 60
        )
        sample = [p for p, row in zip(feed, rows, strict=True) if len(row.split()) > 6][
            ::113
        ]
        n, m = verify(k, pairs + sample)
        metrics.append([k, n, m])
    table("parity.csv", "history boards moves", metrics)
    print(metrics, flush=True)


def games_audit():
    from rounds import panel

    for name, paths, arms, start, step in [
        ("panel", "openings", range(5), 0, 96),
        ("repeat", "repeat", [1, 2], 1000, 128),
    ]:
        roots = (out / f"{paths}.txt").read_text().splitlines()
        for k in range(3):
            small = {start + j: roots[j] for j in range(0, len(roots), step)}
            expected = sorted(
                r
                for h in range(4)
                for r in lines(f"{name}-{k}-{h}.gz")
                if int(r.split()[0]) in small
            )
            assert sorted(panel(k, small, arms).decode().splitlines()) == expected
            print(name, k, len(expected), flush=True)


if __name__ == "__main__":
    import sys

    if "games" in sys.argv:
        games_audit()
    else:
        main()
