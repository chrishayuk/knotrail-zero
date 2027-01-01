"""Independent, on-demand deployment of the very same addresses and coefficients."""

from logbook import table, out
from fetch import programs, Address, names, N
from score import atoms, Batch
from portable import parent, indices, terms, codes, holds, marks
from verify_judgement import board
from rounds import state
from games import replay
import numpy as np

rays = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]


class Reader:
    def __init__(self, b):
        self.cache = {}
        self.cells = np.ones(65, np.int8)
        self.cells[64] = 0
        stable = marks(b, 8)[-1]
        for m, c in b.items():
            self.cells[m] = 2 + int(c < 0) + 2 * ((stable >> m) & 1)
        n = len(b)
        self.active = [True, n <= 32, n > 32, n <= 48, n > 48]

    def get(self, t, m):
        if t == N:
            return True
        key = t, m
        if key in self.cache:
            return self.cache[key]
        k, group, i = atoms[t]
        if group == "base":
            sites, masks, w = parent(k, 8)
            result = bool(w[i] and (codes[self.cells[sites[m, i]]] & masks[i]).all())
        else:
            gate, w, x, c, y, d = terms(k, False)
            view = self.cells[indices(8)[m]]
            result = bool(
                self.active[gate[i]]
                and w[i]
                and (
                    holds[view[:, x[i]], c[i]]
                    & ((y[i] < 0) | holds[view[:, y[i]], d[i]])
                ).any()
            )
        self.cache[key] = result
        return result

    def feature(self, rule, m):
        op, g, locus, test, dirn, step, pool, _ = map(int, rule)
        if not self.get(g, m):
            return 0
        if op == 0:
            return 64 * int(self.get(test, m))
        if op in (1, 2):
            tests = range(pool, N, 24) if op == 1 else [test]
            return (
                sum(self.get(t, i) for t in tests for i in range(64)) + len(tests) // 2
            ) // len(tests)
        y, x = divmod(int(m), 8)
        dy, dx = rays[dirn]
        if op == 3:
            h, w = divmod(step, 15)
            dy, dx = h - 7, w - 7
        for _ in range(7):
            y += dy
            x += dx
            if not (0 <= y < 8 and 0 <= x < 8):
                break
            at = 8 * y + x
            if op in (3, 6) or self.get(locus, at):
                if self.get(test, at):
                    return 64
                if op != 5:
                    break
        return 0


def direct(k, pos, arm):
    # The frozen board-only offset uses only the original legal-action evaluator.
    data = Batch(k, [pos])
    if arm == 0:
        return data.moves, data.base, 0
    reader = Reader(board(pos))
    rules, w = programs(k)
    values = np.array(
        [[reader.feature(r, m) for r in rules[arm - 1]] for m in data.moves]
    )
    return (
        data.moves,
        data.base + np.einsum("ij,j->i", values, w[arm - 1]) / 64,
        len(reader.cache),
    )


def verify():
    starts = (out / "starts.txt").read_text().splitlines()
    positions = [state(replay(8, bytes.fromhex(p))[0], 1) for p in starts[::6]]
    rows = []
    for k in range(3):
        b = Address(k, positions)
        scores = b.predictions(k)
        for a, name in enumerate(names):
            reads = []
            for pos, sl in zip(positions, b.slices(), strict=True):
                ms, z, count = direct(k, pos, a)
                assert np.array_equal(ms, b.moves[sl])
                assert np.allclose(z, scores[a, sl], atol=1e-12, rtol=0)
                assert np.array_equal(
                    z == z.max(), scores[a, sl] == scores[a, sl].max()
                )
                reads.append(count)
            rows.append(
                [
                    k,
                    name,
                    len(positions),
                    len(b.moves),
                    np.mean(reads),
                    min(reads),
                    max(reads),
                ]
            )
        print(k, len(positions), flush=True)
    table("lazy.csv", "history arm boards moves mean_probes min max", rows)


if __name__ == "__main__":
    verify()
