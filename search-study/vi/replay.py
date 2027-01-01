"""Independent array-based legality and adversarial assessment audit."""

from measure import load
from data import put, out
import sys
from functools import lru_cache

sys.path.insert(0, "search-study/othello-replay")
from score import replay, move
from panel import apply, options


def board(row):
    path, x, y = row
    b, c = replay(path)
    assert [
        sum(1 << i for i, a in enumerate(b) if a == t) for t in [c, "BW"[c == "B"]]
    ] == [x, y]
    return b, c


def check():
    roots = load("end.json.gz")
    proofs = [load(f"proof-{k}.gz") for k in range(12)]
    count = 0
    for i, r in enumerate(roots):
        b, c = board(r)
        truth = {m: move(b, c, m) for m in options(b, c)}
        count += len(truth)
        for d in proofs:
            a, v = d["rows"][i]
            assert dict(zip(a[::2], a[1::2])) == truth
            assert len(v) == len(d["names"]) * 2
            for m, z in zip(v[::2], v[1::2]):
                assert -1 <= z <= truth[m] <= 1
    print("verified exact legal values", count, flush=True)


def replay_matches():
    bases = [board(r) for r in load("opening.json.gz")]

    @lru_cache(None)
    def finish(i, path):
        b, c = bases[i]
        assert c == "B"
        b = list(b)
        for t, m in enumerate(bytes.fromhex(path)):
            apply(b, "BW"[t % 2], m)
        assert all(not options(b, s) for s in "BW")
        return b.count("B") - b.count("W")

    d = {}
    for k in range(12):
        games = load(f"games-{k}.gz")
        assert len(games["rows"]) == 256
        d[str(k)] = {
            m: [
                finish(i // 2, row[j]) * (-1) ** (i % 2)
                for i, row in enumerate(games["rows"])
            ]
            for j, m in enumerate(games["names"])
        }
    print("legal completions", finish.cache_info(), flush=True)
    put(out / "margins.json.gz", d)


if __name__ == "__main__":
    replay_matches()
    check()
