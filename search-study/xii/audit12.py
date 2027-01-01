"""Recheck panel separation, policy wiring, endpoint games and sampled exact values."""

from functools import lru_cache
import json
from xii import read, inputs, pairs, exclude, out, cpu, record, offer, restrict
from lattice import key
from inputs import board, options
from score import move
from inputs import apply, lab, write_panel
from xii import work
import subprocess
from examine import batch
from retest12 import folder


def canonical(g, a, b):
    if g == "o":
        return key(a, b)

    def flip(v):
        return sum(1 << (i // 8 * 8 + 6 - i % 8) for i in range(48) if v & (1 << i))

    return min((a, b), (flip(a), flip(b)))


def separation(g):
    seen = {canonical(g, *p) for p in exclude(g)}
    holdout = set()
    for d, sets in [
        (out, ["roots", "games", "challenge"]),
        (folder, ["roots", "games"]),
    ]:
        for s in sets:
            for a, b, *_ in read(d / f"{g}-{s}.gz"):
                k = canonical(g, a, b)
                assert k not in seen and k not in holdout
                holdout.add(k)
    prior = set()
    for i in range(3):
        raw = read(out / f"{g}-train{i}.gz")
        training = {canonical(g, a, b) for a, b, *_ in raw["rows"]}
        assert len(training) == 768 and not training & (prior | seen | holdout)
        visits = set(map(tuple, raw["visited"]))
        assert training <= visits and not visits & (seen | holdout)
        prior.update(visits)
    print(
        g,
        "disjoint sampled roots",
        len(holdout),
        "and training states",
        len(prior),
        flush=True,
    )


lines = [
    tuple(x + dx * k + 8 * (y + dy * k) for k in range(4))
    for x in range(7)
    for y in range(6)
    for dx, dy in [(0, 1), (1, 1), (1, 0), (1, -1)]
    if 0 <= x + dx * 3 < 7 and 0 <= y + dy * 3 < 6
]
assert len(lines) == 69


def c4_moves(a, b):
    return {
        x: next(y * 8 + x for y in range(6) if not (a | b) & (1 << (y * 8 + x)))
        for x in range(7)
        if not (a | b) & (1 << (40 + x))
    }


@lru_cache(12000)
def solve(a, b):
    if any(all(b & (1 << i) for i in v) for v in lines):
        return -1
    return max((-solve(b, a | (1 << i)) for i in c4_moves(a, b).values()), default=0)


def truth(g, r):
    a, b, path = r[:3]
    if g == "o":
        p, c = board([path, a, b])
        return {m: move(p, c, m) for m in options(p, c)}
    u = v = 0
    for m in bytes.fromhex(path):
        u, v = v, u | (1 << c4_moves(u, v)[m])
    assert (u, v) == (a, b)
    return {m: -solve(b, a | (1 << i)) for m, i in c4_moves(a, b).items()}


def walk(node, x):
    while "col" in node:
        node = node["left" if x[node["col"]] <= node["threshold"] else "right"]
    return node["value"]


def check(g):
    trees = read(out / f"{g}-trees.json")
    cfg = out / f"{g}-models21.txt"
    number = 0
    for d, classes in [(out, ["roots", "challenge"]), (folder, ["roots"])]:
        data = read(d / (g + "-11-exam.gz" if d == out else g + "-exam.gz"))
        for name in classes:
            rows = read(d / f"{g}-{name}.gz")
            proof = data[name]
            indices = list(range(0, len(rows), max(len(rows) // 32, 1)))
            for i in indices:
                values = truth(g, rows[i])
                y = proof[i]
                assert y[0] == max(values.values()) and all(
                    values[m] == v and (not w or v == 1) for m, v, w in y[1:]
                )
                number += 1
            if name != "challenge":
                continue
            trace = inputs(g, 11, "inspect", cfg, body=pairs(rows))
            for r, s, line in zip(rows, proof, trace, strict=True):
                features, moves, alpha, *scores = json.loads(line)
                assert features == r[5] and moves == [m for m, v, w in s[1:]]
                for j, arm in enumerate(data["names"][5:9]):
                    vals = [walk(k[arm], features) for k in trees]
                    want = (
                        sum((1 + v) / 2 for v in vals) / 3
                        if arm == "continuous"
                        else float(sum(v > 0 for v in vals) >= 2)
                    )
                    assert abs(alpha[j + 5] - want) < 1e-12
                for m, w in zip(moves, alpha, strict=True):
                    assert (
                        m
                        == max(
                            scores,
                            key=lambda z: z[2] if w == 1 else z[1] + w * (z[2] - z[1]),
                        )[0]
                    )
    print(
        g,
        "exact roots",
        number,
        "replayed disagreement moves",
        len(trace) * len(data["names"]),
        flush=True,
    )


def endpoints(start=0):
    for h in range(start, 12):
        entry = offer(h, 7)[0]
        addition = offer(11, 7)[1]
        items = {"entry": entry, "on": restrict(entry, addition, 1)}
        exam = read(out / f"o-{h}-exam.gz")
        roots = read(out / "o-roots.gz")
        lines, _ = batch(h, items, "prove", [(a, b) for a, b, *_ in roots])
        for raw, vals in zip(lines, exam["roots"], strict=True):
            left, right = raw.split("|")
            truth = list(map(int, left.split()))
            z = list(map(int, right.split()))
            assert vals[0] == max(truth[1::2])
            for i in [0, 1]:
                assert (vals[i + 1][0], vals[i + 1][2]) == (
                    z[2 * i],
                    int(z[2 * i + 1] == 1),
                )
        starts = read(out / "o-games.gz")
        f = work / "audit-panel"
        write_panel(h + 1, items, f)
        paths = subprocess.check_output(
            [lab / "play", f], input=pairs(starts), text=True
        ).splitlines()
        a = []
        for (x, y, path), line in zip(starts, paths, strict=True):
            position, color = board([path, x, y])
            turn = color + ("B" if color == "W" else "W")
            codes = line.split()
            assert codes[0] == codes[1] and len(codes) == 4
            score = 0
            for i, code in enumerate(codes[2:]):
                cells = list(position)
                for j, move_id in enumerate(bytes.fromhex(code)):
                    apply(cells, turn[j % 2], move_id)
                assert not options(cells, "B") and not options(cells, "W")
                margin = cells.count(turn[i]) - cells.count(turn[1 - i])
                score += 1 + int(margin > 0) - int(margin < 0)
            a.append(score)
        assert a == [r[1] for r in exam["games"]]
        print(
            h,
            "existing address copies",
            sum(t[1:4] == [7, 24, -1] for t in entry),
            flush=True,
        )


if __name__ == "__main__":
    t = cpu()
    for g in ("o", "c"):
        separation(g)
        check(g)
    endpoints()
    record("audit", cpu() - t)
