"""A second policy interpreter and adversarial verifier for selected six-empty games.

Use ordinary cell indexing, fully expand opponent replies, and compare to archived
Rust decisions. This module knows nothing about the training engine.
"""

from functools import lru_cache
from itertools import product
import math
import json
import sys
from measure import load, p

sys.path.insert(0, str(p.parents[1] / "search-study/othello-replay"))
from panel import start, apply, options
from score import move
from witness import signals


@lru_cache(None)
def source(base):
    rows = (
        (p.parent / "iv" / "results" / str(671104 + base) / "4-1.policy")
        .read_text()
        .splitlines()
    )
    templates = []
    for row in rows:
        _, weight, _, *cells = row.split()
        templates.append(
            (float(weight), [tuple(map(int, cell.split(","))) for cell in cells])
        )
    table = json.loads((p.parent / "consume/results/catalogs.json").read_text())[
        f"{base}-chain-512"
    ]
    return templates, table


def locate(i, dy, dx):
    y, x = divmod(i, 8)
    y += dy
    x += dx
    return 8 * y + x if 0 <= y < 8 and 0 <= x < 8 else -1


def closure(cells, table):
    old = cells[:]
    for _ in range(65):
        now = old.copy()
        for i, v in enumerate(old):
            if v not in (1, 2):
                continue
            codes = []
            for dy, dx in product(range(-1, 2), repeat=2):
                if not (dx or dy):
                    continue
                q = locate(i, dy, dx)
                z = old[q]
                codes.append(
                    0
                    if q < 0
                    else 1
                    if not z
                    else 2 + int(v % 2 != z % 2) + 2 * int(z > 2)
                )
            for dy, dx, *allowed in table:
                if all(
                    mask >> c & 1 for mask, c in zip(allowed, codes, strict=True)
                ) and any(
                    (a := locate(i, dy * j, dx * j)) >= 0 and not old[a]
                    for j in range(1, 8)
                ):
                    break
            else:
                now[i] += 2
        if now == old:
            return now
        old = now
    raise AssertionError


@lru_cache(4096)
def observe(b, player, base):
    x = [0 if c == "." else 1 if c == player else 2 for c in b]
    templates, table = source(base)
    marked = closure(x, table)
    rows = {}
    for m in options(b, player):

        def passes(dy, dx, mask):
            j = locate(m, dy, dx)
            return mask & (8 if j < 0 else 1 << x[j])

        w = 0.0
        for weight, cells in templates:
            if all(passes(*pair) for pair in cells):
                w += weight
        rows[m] = (math.trunc(w * 1e6 + math.copysign(0.5, w)), signals(marked, m))
    return rows


def evaluate(b, side, base, terms):
    scores = {}
    for m, (prior, s) in observe(b, side, base).items():
        active = {0: 1}
        effects = []
        for i, left, r, g, parent, w in terms:
            assert g == -1 and parent == 0 or g >= 0 and terms[g][0] == parent
            active[i] = (s[left] & s[r]).bit_count() if active[parent] else 0
            effects.append(w * active[i])
        scores[m] = [prior + sum(effects), prior, effects]
    return scores


def advance(b, c, m):
    a = list(b)
    apply(a, c, m)
    return "".join(a)


def proof(b, side, player, base, terms):
    other = "W" if side == "B" else "B"
    ms = options(b, side)
    if not ms:
        if not options(b, other):
            z = b.count(player) - b.count("BW"[player == "B"])
            return {"v": int(z > 0) - int(z < 0), "ends": 1, "swing": z, "line": []}
        ms = [64]
    if side == player and len(ms) > 1:
        vals = evaluate(b, side, base, terms)
        ms = [max(vals, key=lambda i: vals[i][0])]
    children = {m: proof(advance(b, side, m), other, player, base, terms) for m in ms}
    q = min(ms, key=lambda i: children[i]["swing"])
    worst = children[q]
    return dict(
        v=worst["v"],
        ends=sum(d["ends"] for d in children.values()),
        swing=worst["swing"],
        line=[q] + worst["line"],
        children=children,
    )


def case(k, idx):
    prefix, a, b = load("end.json.gz")[idx]
    board = start()
    for i, m in enumerate(bytes.fromhex(prefix)):
        apply(board, "BW"[i % 2], m)
    c = "BW"[(len(prefix) // 2) % 2]
    board = "".join(board)
    assert [
        sum(1 << j for j, v in enumerate(board) if v == s) for s in [c, "BW"[c == "B"]]
    ] == [a, b]
    base = (k + 1) % 3
    truth = {m: move(board, c, m) for m in options(board, c)}
    rust = load(f"proof-{k}.gz")
    labels, out = rust["rows"][idx]
    assert truth == dict(zip(labels[::2], labels[1::2]))
    arms = {}
    for m in ["A", "P"]:
        states = []
        for i, r in enumerate(load(f"run-{k}-{m}-32.json.gz")):
            j = rust["names"].index(f"{m}.{i}")
            scores = evaluate(board, c, base, r["terms"])
            choice = max(scores, key=lambda h: scores[h][0])
            tree = proof(board, c, c, base, r["terms"])
            assert [choice, tree["v"]] == out[2 * j : 2 * j + 2], (
                k,
                m,
                i,
                choice,
                tree["v"],
                out[2 * j : 2 * j + 2],
            )
            states.append(dict(scores=scores, choice=choice, tree=tree, pin=r["pin"]))
        arms[m] = states
    return dict(
        k=k, index=idx, board=board, prefix=prefix, turn=c, truth=truth, arms=arms
    )


if __name__ == "__main__":
    for i in [401, 349, 218]:
        c = case(0, i)
        print(i, c["turn"], c["truth"])
        for m, states in c["arms"].items():
            t = states[2]
            print(
                m,
                t["choice"],
                t["tree"]["v"],
                t["tree"]["ends"],
                t["tree"]["swing"],
                [s["choice"] for s in states],
            )
