"""Check the exported evidence with no model loader, search teacher or solver."""

import sys, math, json, tempfile, subprocess, hashlib
from pathlib import Path
from statistics import mean, stdev
from collections import Counter

home = Path(__file__).resolve().parent
sys.path.insert(0, str(home.parent / "gap"))
from audit import get as fetch, key, score

L = home / "results"


def get(n):
    return fetch(n, L)


def prev(n):
    return fetch(n, home.parent / "teachers" / "results")


def ci(xs):
    v = list(xs)
    w = {6: 2.571, 192: 1.9725}[len(v)] * stdev(v) / math.sqrt(len(v))
    return [round(y, 5) for y in (mean(v), mean(v) - w, mean(v) + w)]


def both(mat):
    return dict(
        openings=ci(map(mean, zip(*mat, strict=True))),
        fits=ci(map(mean, mat)),
        build0=ci(mat[0]),
        scores=list(map(mean, mat)),
    )


def delta(a, b):
    return both(
        [[x - y for x, y in zip(l, r, strict=True)] for l, r in zip(a, b, strict=True)]
    )


def competitive():
    f = get("frozen")
    hold = get("hold")
    d, r = get("dev-roots"), get("hold-roots")
    assert (
        len(d) == len(r) == 192
        and len({key(x[:6]) for x in r + d}) == len({key(x) for x in r + d}) == 384
    )
    assert all(len(x) == 8 and key(x[:6]) % 2 for x in r + d)
    logs = []

    def check(roots, data):
        for p, pair in zip(roots, data, strict=True):
            logs.append("R " + bytes(map(int, p)).hex())
            assert len(pair) == 2
            for j, (s, y) in enumerate(pair):
                logs.append("G " + bytes(map(int, s)).hex() + " " + str((-1) ** j * y))
        return score(data)

    dev = {k: [check(d, get(f"dev-{k}{i}")) for i in range(6)] for k in f["dev"]}
    assert {k: list(map(mean, mat)) for k, mat in dev.items()} == f["dev"]
    assert (
        f["nominee"]
        == hold["arm"]
        == max(dev, key=lambda k: mean(f["dev"][k]))
        == "pair"
    )
    assert [get(f"pair{i}")["pin"] for i in range(6)] == f["pins"]
    old = check(r, hold["old"])
    new, vs = [[check(r, h[k]) for h in hold["games"]] for k in ["new", "versus"]]
    assert max(map(mean, vs)) < 50
    with tempfile.TemporaryDirectory() as t:
        exe = Path(t) / "grid"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", home.parent / "rc2/cscan.rs", "-o", exe],
            check=True,
        )
        print(
            "Grid audit",
            subprocess.check_output(
                [exe], text=True, input="\n".join(logs) + "\n"
            ).strip(),
        )
    return dict(
        dev={k: mean(x) for k, x in f["dev"].items()},
        uniformDifference=delta(dev["pair"], dev["uniform"]),
        new=both(new),
        versus=both(vs),
        old=ci(old),
        paired=delta(new, [old] * 6),
    )


def board(p):
    c = [""] * 7
    for i, m in enumerate(map(int, p)):
        c[m] += "XO"[i % 2]
    return c


def signature(p):
    x = board(p)
    return tuple(min(x, x[::-1]))


def legal(p):
    return [i for i in "0123456" if p.count(i) < 6]


def win(p, same=False):
    b = board(p)
    if same:
        # Test the previous player's existing landing, without changing gravity.
        u = int(p[-1])
        b[u] = b[u][:-1] + "XO"[len(p) % 2]
    x = int(p[-1])
    y = len(b[x]) - 1
    for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
        for st in range(-3, 1):
            if all(
                0 <= i < 7 and 0 <= j < len(b[i]) and b[i][j] == b[x][y]
                for i, j in ((x + t * dx, y + t * dy) for t in range(st, st + 4))
            ):
                return True
    return False


def finishes(p):
    return [m for m in legal(p) if win(p + m)]


def prove(p, a, b, c):
    q = p + str(a)
    assert str(a) in legal(p) and not win(q) and not finishes(q)
    blocks = [m for m in legal(q) if win(q + m, True)]
    assert blocks == [str(b)] and all(finishes(q + m) for m in legal(q) if m != str(b))
    t = q + str(b)
    assert str(c) in legal(t)
    s = t + str(c)
    if win(s):
        return "early"
    assert legal(s)
    assert all(not win(s + i) and finishes(s + i) for i in legal(s))


def witness():
    e = get("401")
    z = e["proof"]
    visited = set()
    leaves = []

    def visit(p):
        if win(p):
            assert len(p) % 2 == 1
            leaves.append(len(p) - 16)
            return
        assert legal(p)
        if len(p) % 2:
            for m in legal(p):
                visit(p + m)
        else:
            visited.add(p)
            assert str(z[p]) in legal(p)
            visit(p + str(z[p]))

    visit("1540055454433333")
    assert visited == set(z)
    c = Counter()
    for row in e["attribution"]:
        x, y = row["scores"]
        assert sum(v for _, _, _, v in row["trees"]) == x - y > 0
        for _, k, t, v in row["trees"]:
            assert (e["features"][0][k] <= t) != (e["features"][1][k] <= t)
            c[k] += v
    return dict(
        nodes=len(z),
        leaves=len(leaves),
        maxMoves=max(leaves),
        splits=c.most_common(),
        differences=sum(a != b for a, b in zip(*e["features"])),
    )


def data():
    t = prev("teacher")
    grade = prev("reached")
    return [
        (p + s[:i], int(s[i]), *grade[p + s[:i]])
        for p, pair in zip(t["roots"], t["games"]["direct"])
        for j, (s, y) in enumerate(pair)
        for i in range(j, len(s), 2)
    ]


def analyse():
    panel = data()
    assert panel[401][0] == "154005545443333"
    bad = {
        signature(p)
        for (p, a, y, _, d), rows in zip(panel, zip(*prev("routes")), strict=True)
        if y[a] != 1 == y[d]
        and all(y[x] != 1 == y[z] and y[m] != 1 for x, z, g, m in rows)
    }
    assert len(bad) == 23
    used = set()
    cost = Counter()
    for h in range(6):
        cost.update(get(f"cpu{h}"))
        for wave in get(f"tape{h}"):
            assert len(wave) == 1024
            for p, v, _, nodes, _ in wave:
                assert 8 <= len(p) <= 19 and not key(p[:6]) % 2
                assert all(signature(p[:i]) not in bad for i in range(8, len(p) + 1))
                used.add(signature(p))
                cost["nodes"] += nodes
                cost["actions"] += sum(x != -3000 for x in v)
    metrics = {}
    bank = [get(f"diagnostic{i}") for i in range(6)]
    for k in bank[0]:
        rows = []
        for fit in bank:
            c = Counter()
            for (p, a, y, t, d), m in zip(panel, map(int, fit[k]), strict=True):
                b = max(x for x in y if x != None)
                assert y[m] != None
                c["available"] += y[a] < b == y[d]
                c["captured"] += y[a] < b == y[d] == y[m]
                c["teacherHarm"] += y[a] == b > y[d]
                c["alsoHarm"] += y[a] == b > y[d] and y[m] < b
                c["copied"] += y[a] == b > y[d] and m == d
                c["gross"] += y[a] < b == y[m]
                c["loss"] += y[a] == b > y[m]
                c["protected"] += signature(p) in bad and y[m] == b
            assert c["available"] == 218 and c["teacherHarm"] == 101, c
            rows.append(c)
        metrics[k] = {s: sum(x[s] for x in rows) for s in rows[0]}
        metrics[k]["401"] = [int(x[k][401]) + 1 for x in bank]
    test = get("test")
    assert not any(signature(p) in bad | used for p, a in test["rows"])
    early = set()
    hits = set()
    for (p, a), matches in zip(test["rows"], test["matches"], strict=True):
        for i, (x, y) in matches:
            q = p + str(i)
            [b] = [m for m in legal(q) if win(q + m, True)]
            ok = False
            for sign in [-1, 1]:
                if i + sign * x == int(b) and 0 <= i + sign * y <= 6:
                    try:
                        if prove(p, i, int(b), i + sign * y) == "early":
                            early.add((p, i, x, y))
                    except AssertionError:
                        continue
                    ok = True
                    break
            assert ok
            hits.add((p, i, x, y))
    uses = set()
    for h, row in enumerate(test["results"]):
        f = get(f"fragment{h}")
        assert all(
            hashlib.sha256((home / n).read_bytes()).hexdigest() == v
            for n, v in zip(
                ["mine.py", "lemma.rs", "build_lemma.py", "static.cpp"],
                f["manifest"]["code"],
                strict=True,
            )
        )
        keys = {tuple(z["offset"]) for z in f["calls"]}
        origins = {}
        for p, a, b, c in f["lessons"]:
            origins.setdefault(min((b - a, c - a), (a - b, a - c)), set()).add(
                key(p[:6])
            )
        assert keys == {k for k, s in origins.items() if len(s) >= 2}
        subset = {r for r in hits if r[2:] in keys}
        assert len(subset) == row["acquired"]["calls"]
        uses |= subset
    return dict(
        diagnostic=metrics,
        cost=cost,
        positions=len(panel),
        trainingBoards=len(used),
        overlap=sum(signature(p) in used for p, *_ in panel),
        early=[len(early), len(early & uses)],
        learnedProofs=len(uses),
        learnedRoots=len({p for p, *_ in uses}),
        proofs=len(hits),
        controls={
            tag: {k: mean(r[tag][k] for r in test["results"]) for k in test["all"]}
            for tag in ["acquired", "random", "shuffled", "withdrawn"]
        },
    )


if __name__ == "__main__":
    result = dict(competitive=competitive(), proof=witness(), **analyse())
    data = json.dumps(result, sort_keys=True, indent=2) + "\n"
    if "--record" in sys.argv:
        (L / "summary.json").write_text(data)
    else:
        assert (L / "summary.json").read_text() == data
    print("Decision, proof and intervention checks passed.")
