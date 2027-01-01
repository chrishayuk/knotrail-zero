"""Independent path referee, source receipts and order/sequence score reconstruction."""

from games import roots, g, out, panel, query
from policy import public, events, exposed, indices, seal
from foundation.investigate.measure import run
from world import replay, advance, key, moves
from itertools import combinations
from pathlib import Path
from statistics import mean
import tempfile
import subprocess
import sys


def inspect(i, seen, ledger):
    games = panel(i)
    amount = 0
    for root, seed, seats in games:
        canonical = key("o", replay("o", bytes.fromhex(root)))
        assert canonical not in seen
        seen.add(canonical)
        assert len(seats) == 2
        for seat, z in enumerate(seats):
            assert z[0].startswith(root)
            if len(z) == 2:
                paths = [z]
            else:
                p, n, actions, x, arms = z
                board = replay("o", bytes.fromhex(p))
                assert (
                    len(p) // 2 % 2 == seat and n == board.count(".") and 16 <= n <= 40
                )
                assert len(set(actions)) == len(arms) == 2
                paths = []
                for m, arm in zip(actions, arms):
                    b = advance("o", board, m)
                    legal = set(moves("o", b))
                    pool = arm["pool"]
                    assert len(set(pool)) == 4 and set(pool) < legal
                    assert sorted(arm["order"]) == list(range(4))
                    for k, (path, v) in enumerate(arm["probe"] + arm["test"]):
                        a, r = bytes.fromhex(path)[:2]
                        assert a == m and r in legal
                        if k < 4:
                            assert r == pool[k]
                            b2 = advance("o", b, r)
                            assert all(q in moves("o", b2) for q in arm["panel"][k])
                            assert bytes.fromhex(path)[2] == arm["panel"][k][0]
                        elif k == 5:
                            assert r not in pool
                        paths.append([p + path, v])
            for path, v in paths:
                value = (-1) ** seat * v
                assert ledger.setdefault(path, value) == value
                amount += 1
    return amount


def decision(z, k, control):
    e = control
    one = indices(e, k[0])
    two = indices(e, k[1], one)
    scores = []
    for i, a in enumerate(z[4]):
        assert one[i] != two[i]
        scores.append(sum(a["probe"][q][1] for q in [one[i], two[i]]))
    return int(scores[1] > scores[0])


def independent(games, prefix=""):
    slots = g.load(out / (prefix + "grants.gz"))
    inputs = list(
        exposed(games, g.load(out / ("freshread.gz" if prefix else "examread.gz")))
    )
    for i, name in enumerate(["natural", "disjoint"]):
        effect = []
        score = []
        baseline = []
        for j, r, s, z in events(games):
            a, b = [arm["test"][i][1] for arm in z[4]]
            wins = []
            for arm in z[4]:
                wins.append(
                    [
                        sum(arm["probe"][k][1] for k in pick)
                        for pick in combinations(range(4), 2)
                    ]
                )
            rate = mean(float(a < b) for a in wins[0] for b in wins[1])
            baseline.append(rate * (b - a) / 2)
        for h, m in enumerate(slots):
            k = g.load(out / f"learner{h}.json")["parent"]["fixed"]
            gains = []
            for idx, (_, r, s, z) in enumerate(events(games)):
                a, b = [arm["test"][i][1] for arm in z[4]]
                order = k[0] + (m["context"][idx][0] or k[1])
                gains.append(decision(z, order, inputs[idx]) * (b - a) / 2)
            score.append(50 * sum(gains) / len(games))
            effect.append(50 * (sum(gains) - sum(baseline)) / len(games))
        a = g.load(out / (prefix + name + ".json"))["methods"]["learned"]
        for label, series in [("gain", score), ("vs_random", effect)]:
            assert (
                max(abs(x - y) for x, y in zip(series, a[label]["fits"], strict=True))
                < 1e-10
            )


def audit(full):
    assert seal() == g.load(out / "freeze.json")
    seen = set()
    ledger = {}
    offers = 0
    n = 0
    for i in range(14):
        n += inspect(i, seen, ledger)
        offers += len(list(events(panel(i))))
    from foundation.investigate.recheck import extra_roots, reproduce

    if full:
        from games import build

        assert build() == g.load(out / "native.json")
        for i, opp, R in [*roots(), *extra_roots()]:
            assert [tuple(t[:2]) for t in panel(i)] == R
            assert query(opp, R[:4]) == panel(i)[:4]
            if i < 6:
                public(panel(i), "read" + str(i))
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "referee"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        observed = subprocess.check_output(
            [exe], input="".join("o " + s + "\n" for s in ledger), text=True
        )
        assert list(map(int, observed.split())) == list(ledger.values())
    print("Verified terminals", n, len(ledger), flush=True)
    run(full)
    independent(sum([panel(i) for i in range(6, 10)], []))
    if full:
        from policy import predict

        games = sum([panel(i) for i in range(10, 14)], [])
        values = public(games, "freshread")
        inputs = list(exposed(games, values))
        for h, expected in enumerate(g.load(out / "fresh-grants.gz")):
            m = g.load(out / f"learner{h}.json")
            for k in expected:
                assert predict(m[k], m["parent"], inputs) == expected[k]
    reproduce(False)
    independent(sum([panel(i) for i in range(10, 14)], []), "fresh-")
    stats = dict(openings=len(seen), offers=offers, records=n, distinct=len(ledger))
    g.write(out / "verified.json", stats)
    print(stats)


if __name__ == "__main__":
    audit("--full" in sys.argv)
