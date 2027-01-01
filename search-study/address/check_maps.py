from logbook import prior
from fetch import Address, N, evaluate
from verify_judgement import contributions, board
import numpy as np


def check():
    rng = np.random.default_rng(680301)
    cases = []
    for k in range(3):
        cases.extend(
            [
                tuple(map(int, r.split()[2:4]))
                for r in prior.lines(f"experience-{k}.gz")
                if len(r.split()) >= 8
            ][::340]
        )
    data = Address(0, cases)
    for pos, field in zip(cases, data.field, strict=True):
        expected = (
            np.column_stack(
                [contributions(board(pos), np.arange(64), k) for k in range(3)]
            )
            != 0
        )
        assert np.array_equal(
            expected, ((field[None, :] >> np.arange(64, dtype=np.uint64)[:, None]) & 1)
        )
    rules = []
    for i in range(84):
        rules.append(
            [
                i % 7,
                N if i % 2 == 0 else int(rng.integers(N)),
                *rng.integers(N, size=2).tolist(),
                int(rng.integers(8)),
                int(rng.integers(225)),
                i % 24,
                0,
            ]
        )
    actual = evaluate(data.data, rules)
    rays = [(y, x) for y in [-1, 0, 1] for x in [-1, 0, 1] if y or x]
    for q, (i, m) in enumerate(zip(data.group, data.moves, strict=True)):
        field = [int(x) for x in data.field[i]] + [(1 << 64) - 1]
        y, x = divmod(int(m), 8)

        def at(t, y, x):
            return 0 <= y < 8 and 0 <= x < 8 and field[t] >> (8 * y + x) & 1

        for j, (op, g, locator, t, d, v, p, _) in enumerate(rules):
            dy, dx = rays[d]
            h, w = divmod(v, 15)
            visits = [
                (y + dy * n, x + dx * n)
                for n in range(1, 8)
                if at(locator, y + dy * n, x + dx * n)
            ]
            pool = field[p:N:24]
            values = [
                64 * at(t, y, x),
                (sum(a.bit_count() for a in pool) + len(pool) // 2) // len(pool),
                field[t].bit_count(),
                64 * at(t, y + h - 7, x + w - 7),
                64 * int(bool(visits) and at(t, *visits[0])),
                64 * any(at(t, *a) for a in visits),
                64 * at(t, y + dy, x + dx),
            ]
            assert actual[q, j] == values[op] * at(g, y, x)
    print(len(cases) * 64 * N, "flag checks", actual.size, "rule checks", flush=True)


if __name__ == "__main__":
    check()
