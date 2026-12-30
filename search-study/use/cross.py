"""Matched, search-free play on unseen board sizes with no adaptation."""

import random
import gzip
import json
import numpy as np
from base import store, table, out
from portable import scores, marks
from games import capture, game, replay
from compare import interval


def play(n, k, j, seat, start):
    path = start.copy()
    b, s = replay(n, start)
    passed = False
    while True:
        moves = {
            p: f for p in range(n * n) if p not in b and (f := capture(b, n, p, s))
        }
        if not moves:
            if passed:
                path.pop()  # Neither side has a move. Do not emit a terminal pass.
                break
            passed = True
            path.append(-1)
        else:
            passed = False
            ms = list(moves)
            if len(ms) > 1:
                plain = len(path) % 2 != seat
                mask = 0 if plain else marks(b, n)[-1]
                z = scores(k, n, b, s, ms, mask, plain)
                rng = random.Random(f"676501/{n}/{j}/{len(path)}")
                a = ms[rng.choice(np.flatnonzero(z == z.max()).tolist())]
            else:
                a = ms[0]
            b.update(dict.fromkeys([a, *moves[a]], s))
            path.append(a)
        s = -s
    return path


def main():
    rows = []
    for n in [8, 10, 12]:
        rng = random.Random(676502 + n)
        sample = []
        while len(sample) < 64:
            trajectory = game(n, rng, False)
            if trajectory and -1 not in trajectory[: n * n // 4 - 4]:
                sample.append(trajectory[: n * n // 4 - 4])
        assert len({tuple(v) for v in sample}) == 64
        name = f"cross{n}.gz"
        if not (out / name).exists():
            records = [
                [j, k, s, play(n, k, j, s, start)]
                for j, start in enumerate(sample)
                for k in range(3)
                for s in range(2)
            ]
            store(name, gzip.compress(json.dumps(records).encode(), mtime=0))
        scoresheet = np.full((3, len(sample), 2), -1.0)
        for j, k, s, path in json.loads(gzip.decompress((out / name).read_bytes())):
            assert path[: len(sample[j])] == sample[j]
            b, _ = replay(n, path)
            assert not any(capture(b, n, i, c) for i in range(n * n) for c in [-1, 1])
            result = sum(b.values()) * (-1) ** s
            assert scoresheet[k, j, s] == -1
            scoresheet[k, j, s] = 50 * (1 + np.sign(result))
        assert scoresheet.min() >= 0
        rows.append(
            [
                n,
                scoresheet.size,
                *interval(scoresheet.mean((0, 2)).tolist()),
                *scoresheet.mean((1, 2)),
            ]
        )
        print(rows[-1], flush=True)
    table("cross.csv", "width games selected_vs_plain lo hi h1 h2 h3", rows[1:])
    table("duel.csv", "width games selected_vs_plain lo hi h1 h2 h3", rows)


if __name__ == "__main__":
    main()
