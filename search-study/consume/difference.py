"""Independent integer certificates of non-additivity on eight legal descendants."""

from pathlib import Path
import sys
from itertools import product
import json
import csv
from io import StringIO
from size_replay import save, compass

root = Path(__file__).resolve().parent
res = root / "results"
sys.path.insert(0, str(root.parent / "iii"))
from reversi_audit import flipped, options  # noqa: E402

weights = [1, -1, -1, 1, -1, 1, 1, -1]
delta = [(0, 1), (1, 1), (0, 2), (1, 2), (2, 2), (0, 3), (1, 3), (0, 4)]
basis = [(i, j) for i in range(48) for j in range(i, 48) if i == j or i // 6 != j // 6]
assert len(basis) == 1056


def near(i, y, x):
    a, b = divmod(i, 8)
    a += y
    b += x
    return a * 8 + b if 0 <= a < 8 and 0 <= b < 8 else -1


def patterns(k):
    name = "plateau" if k < 3 else "induced"
    d = json.loads((res / f"{name}-{k % 3}.json").read_text())
    old = {r[0] for r in d["stalled"]}
    return [r + [int(r[4] > 0 and r[4] not in old)] for r in d["library"]]


def reconstruct(p, k):
    b = {28: 1, 35: 1, 27: -1, 36: -1}
    s = 1
    for i in p:
        if i == 64:
            assert not options(b, s) and options(b, -s)
        else:
            assert 0 <= i < 64
            taken = flipped(b, s, i)
            assert taken
            for q in taken + [i]:
                b[q] = s
        s = -s
    x = [0 if j not in b else 1 if b[j] == s else 2 for j in range(64)]
    entries = json.loads((res / "catalogs.json").read_text())[f"{k % 3}-chain-512"]
    for _ in range(65):
        nxt = x.copy()
        for i, v in enumerate(x):
            if not 0 < v < 3:
                continue

            def code(q):
                if q < 0:
                    return 0
                if x[q] == 0:
                    return 1
                return 2 + int(x[q] % 2 != v % 2) + 2 * int(x[q] > 2)

            for y, u, *bits in entries:
                if not any(
                    (q := near(i, h * y, h * u)) >= 0 and x[q] == 0 for h in range(1, 8)
                ):
                    continue
                if all(
                    flag & (1 << code(near(i, *d)))
                    for flag, d in zip(bits, compass, strict=True)
                ):
                    break
            else:
                nxt[i] += 2
        if x == nxt:
            return x, options(b, s)
        x = nxt
    raise AssertionError


def signals(x, p):
    words = [0] * 48
    for i, (dy, dx) in enumerate(delta):
        for t in range(8):
            y, u = (dx, dy) if t & 1 else (dy, dx)
            q = near(p, -y if t & 2 else y, -u if t & 4 else u)
            category = 0 if q < 0 else [1, 2, 3, 2, 3][x[q]]
            words[6 * i + category] |= 1 << t
            if q >= 0 and x[q] > 2:
                words[6 * i + x[q] + 1] |= 1 << t
    return words


def activation(words, terms):
    act = {0: 1}
    total = later = 0
    for idx, i, j, gate, parent, w, post in terms:
        assert (parent == 0 and gate == -1) or (gate >= 0 and terms[gate][0] == parent)
        y = (words[i] & words[j]).bit_count() if act[parent] else 0
        total += w * y
        later += w * y * post
        act[idx] = y
    return act, total, later


def diff(a):
    return sum(u * v for u, v in zip(weights, a, strict=True))


def evaluate(worlds, p, terms):
    matrix = [signals(x, p) for x in worlds]
    for i, j in basis:
        assert diff([(w[i] & w[j]).bit_count() for w in matrix]) == 0
    return [activation(w, terms) for w in matrix]


def cuts(worlds):
    switches = [[] for _ in range(3)]
    for j in range(64):
        varying = [
            b
            for b in range(3)
            if any(worlds[t][j] != worlds[t ^ (1 << b)][j] for t in range(8))
        ]
        assert len(varying) <= 1
        if varying:
            switches[varying[0]].append(j)
    assert all(switches)
    return switches


def small(worlds, groups, p, terms, node):
    # Telescope each group of changes into single-cell changes. At least one
    # non-zero third difference must remain. These inputs are abstract.
    for triplet in product(*(range(len(g)) for g in groups)):
        states = []
        for mask in range(8):
            case = worlds[0].copy()
            for b, (g, count) in enumerate(zip(groups, triplet, strict=True)):
                for j in g[: count + ((mask >> b) & 1)]:
                    case[j] = worlds[7][j]
            states.append(case)
        y = [activation(signals(x, p), terms)[0][node] for x in states]
        if diff(y):
            evaluate(states, p, terms)
            assert list(map(len, cuts(states))) == [1, 1, 1]
            return dict(
                start=states[0],
                end=states[-1],
                positions=cuts(states),
                y=y,
                delta=diff(y),
            )
    raise AssertionError


def certify(case):
    k = case["fit"]
    ts = patterns(k)
    a, b = case["pair"]
    node = case["term"]
    worlds = []
    for j in range(8):
        path = case["path"] + [
            case["options"][2 * t + ((j >> t) & 1)] for t in range(3)
        ]
        x, legal = reconstruct(path, k)
        assert a in legal and b in legal
        worlds.append(x)
    groups = cuts(worlds)
    first, second = [evaluate(worlds, p, ts) for p in (a, b)]
    margin = [q[1] - p[1] for p, q in zip(first, second, strict=True)]
    later = [q[2] - p[2] for p, q in zip(first, second, strict=True)]
    ys = [q[0][node] - p[0][node] for p, q in zip(first, second, strict=True)]
    assert diff(margin) == case["margin"] != 0
    assert diff(later) == case["later"] != 0 and diff(ys)
    index = {t[0]: t for t in ts}
    assert index[node][6] == 1
    chain = [node]
    while index[chain[-1]][4]:
        chain.append(index[chain[-1]][4])
    p = b if diff([q[0][node] for q in second]) else a
    abstract = small(worlds, groups, p, ts, node)
    return dict(
        **case,
        states=worlds,
        groups=groups,
        values=margin,
        values2=later,
        termValues=ys,
        termWeight=index[node][5],
        chain=chain[::-1],
        abstract=dict(**abstract, action=p),
    )


if __name__ == "__main__":
    cases = [certify(x) for x in json.loads((res / "cubes.json").read_text())]
    assert len({x["fit"] for x in cases}) == len(cases)
    script = json.dumps(cases, separators=(",", ":"))
    save(res / "differences.json", (script + "\n").encode())
    buf = StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(
        "fit root ply a b term weight delta_term delta_later delta_all abstract_delta".split()
    )
    for s in cases:
        row = [
            s["fit"],
            s["source"],
            len(s["path"]),
            *s["pair"],
            s["term"],
            s["termWeight"],
            diff(s["termValues"]),
            s["later"],
            s["margin"],
            s["abstract"]["delta"],
        ]
        print(*row, flush=True)
        w.writerow(row)
    save(res / "differences.csv", buf.getvalue().encode())
    if (root / "interaction.in").exists():
        save(
            root / "interaction.html",
            (root / "interaction.in")
            .read_text()
            .replace(
                "__STYLE__",
                (root / "inference.in")
                .read_text()
                .split("<style>")[1]
                .split("</style>")[0],
            )
            .replace("__DATA__", script)
            .encode(),
        )
