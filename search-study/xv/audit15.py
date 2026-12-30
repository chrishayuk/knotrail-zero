"""Independent Python replay of the live policies using the original term files."""

from functools import lru_cache
from evidence15 import out, old, xiv, cpu, receipt, read, families, policy
from exam15 import check
from live15 import jobs
from audit12 import truth, c4_moves
from learn13 import predict
import replay13 as py
from statistics import mean

models = read(xiv / "trees.gz")
former = read(old / "c-learn.gz")["models"]


def replay(keys, i):
    h, kind, _ = keys[0].split("-", 2)
    seq = policy(h, "restore")
    mid = len(seq) // 2
    ids = []
    for key in keys:
        j = int(key.split("-")[2])
        if kind == "add":
            ids.append(len(seq))
            seq.append(policy(h, "add")[j])
        else:
            ids.append(j)
    omit = set(ids)
    assert len(omit) == 3
    py.terms[:] = [
        (float(v.split()[1]), [tuple(map(int, p.split(","))) for p in v.split()[3:]])
        for v in seq
    ]
    py.literals.cache_clear()
    offsets = read(out / "offsets.json")

    def evaluate(a, b, p):
        v, conds = py.literals(p)
        for bit, m in conds:
            v &= m[1 if bit & a else 2 if bit & b else 0]
        low = group = 0.0
        high = [0.0, 0.0, 0.0]
        while v:
            j = (v & -v).bit_length() - 1
            w = py.terms[j][0]
            if j not in omit:
                low += w
                if j < mid:
                    group += w
                for k in range(3):
                    high[k] += w
            else:
                high[ids.index(j)] += w
            v &= v - 1
        return low, high, group

    @lru_cache(32000)
    def decisions(a, b):
        moves = c4_moves(a, b)
        if len(moves) == 1:
            return [next(iter(moves))] * 9, 0, 0
        scores = {m: evaluate(a, b, p) for m, p in moves.items()}
        x = max(moves, key=lambda m: scores[m][0])
        offers = []
        for k, key in enumerate(keys):
            y = max(moves, key=lambda m: scores[m][1][k])
            if x == y:
                continue
            rows = {m: (u, v[k], z) for m, (u, v, z) in scores.items()}
            f = py.vector(a, b, moves, rows, x, y)

            def estimate(trees):
                return (
                    sum(
                        sum(py.leaf(t, f) for t in v["expanded"]) / len(v["expanded"])
                        for v in trees
                    )
                    / 3
                )

            v = estimate(models)
            d = offsets[f"{i}-{key}"]["32"]
            c = v + d["offset"]
            offers.append(
                (
                    y,
                    [
                        0.0,
                        v,
                        estimate(former),
                        d["gain"],
                        d["success"],
                        v + d["safe"],
                        c if k == 0 else 0.0,
                        c if k <= 1 else 0.0,
                        c,
                    ],
                )
            )
        acts = [
            max([(x, 0.0)] + [(m, w[t]) for m, w in offers], key=lambda a: a[1])[0]
            for t in range(9)
        ]
        return acts, len(offers), len({m for m, _ in offers})

    py.policy = lambda a, b: decisions(a, b)[0]
    return decisions


def main():
    check()
    t = cpu()
    total = 0
    for tag in families:
        for i in (0, 1):
            for k in read(out / "offers.json")[tag]:
                data = read(out / f"exam-{i}-{k}.gz")
                for row, proof, tr in zip(
                    data["rows"], data["proof"], data["trace"], strict=True
                ):
                    exact = truth("o" if tag == "othello" else "c", row)
                    assert max(exact.values()) == proof[0] and all(
                        exact[m] == v for m, v, _ in proof[1:]
                    )
                    for col, trees in [(7, models), (8, former)]:
                        assert (
                            abs(
                                mean(predict(m["expanded"], tr[0]) for m in trees)
                                - tr[2][col]
                            )
                            < 1e-12
                        )
                    total += 1
                teacher = read(out / f"teach-{i}-{k}.gz")
                assert len(teacher["rows"]) == 64
    print("independent exact and judge checks", total, flush=True)
    root_count = played = proofs = 0
    original = list(jobs())
    for job, keys in original + [
        (j.replace("restore", "confirm"), k) for j, k in original if "restore" in j
    ]:
        decisions = replay(keys, job[0])
        data = read(out / f"live-{job}.gz")
        roots = read(out / f"roots-{job}.gz")["rows"]
        for j, ((a, b, _), (m, w, n, d)) in enumerate(
            zip(roots, data["roots"], strict=True)
        ):
            assert decisions(a, b) == (m, n, d), (job, j)
            root_count += 1
            arms = (
                range(9)
                if j % 16 == 0
                else ([0, 2] if job.endswith("103-confirm") else [])
            )
            for arm in arms:
                assert py.verify(a, b, arm) == w[arm]
                proofs += 1
        games = read(out / f"games-{job}.gz")["rows"]
        for j, ((a, b, _), (result, _)) in enumerate(
            zip(games, data["games"], strict=True)
        ):
            arms = (
                [0, 1, 2, 8]
                if j % 32 == 0
                else ([2] if job.endswith("103-confirm") else [])
            )
            for arm in arms:

                def play(us):
                    u, v = a, b
                    while (u | v).bit_count() < 42:
                        u, v = py.play(u, v, decisions(u, v)[0][arm if us else 0])
                        if py.won(v):
                            return 2 if us else 0
                        us = not us
                    return 1

                assert play(True) + play(False) == result[arm]
                played += 1
        if job.endswith("confirm"):
            data = read(out / f"clash-{job}.gz")
            saved = read(out / "follow.gz")[job]["clash"]
            for j, row in enumerate(data["rows"]):
                a, b, _ = row
                moves, n, d = decisions(a, b)
                assert d >= 2
                exact = truth("c", row)
                for k, arm in [("xiv", 1), ("xiii", 2), ("calibrated", 8)]:
                    assert saved[k][j][1] == (exact[moves[arm]] - exact[moves[0]]) / 2
        print(job, root_count, proofs, played, flush=True)
        decisions.cache_clear()
    receipt("audit", t)


if __name__ == "__main__":
    main()
