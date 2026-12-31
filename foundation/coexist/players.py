"""Private Othello branch selection. No guarantee verifier on the learning path."""

import sys
from pathlib import Path
from random import Random
from functools import lru_cache
from hashlib import sha256

sys.path.insert(0, "foundation/two")
from train import cycle as cycle
from world import (
    load,
    write as write,
    moves,
    choose,
    context,
    advance,
    key,
    replay,
    sample,
    exclusions,
    outcome as outcome,
)

old = Path("foundation/two/results")
out = Path("foundation/coexist/results")
scratch = Path("work/coexist")
models = load(old / "o0-net.json")["models"]
parents = [models[8], models[10]]
roots = load(old / "o-boards.json")["ends"]
cases = [63, 98, 111]


def vote(program, x):
    hits = []
    switch = False
    for e in program["entries"]:
        r = e["rule"]
        hit = (
            e["accepted"]
            and (r["parent"] is None or hits[r["parent"]])
            and ((x[r["feature"]] > r["cut"]) == r["above"])
        )
        hits.append(hit)
        if hit and e["authority"]["execution"]:
            switch = r["challenge"]
    return int(switch)


@lru_cache(100000)
def offers(b, p):
    m = moves("o", b)
    if len(m) == 1:
        return (m[0],) * 2
    a = [choose("o", b, p, k) for k in (0, 1)]
    if a[0] == a[1]:
        return tuple(a)
    x = context("o", b, p, a)
    return tuple(a[vote(program, x)] for program in parents)


def forbidden():
    seen, _ = exclusions("o")
    for p in roots:
        seen.add(key("o", replay("o", p)))
    # Reserve every legal descendant of each video fixture including passes.
    visited = set()

    def visit(b):
        if b in visited:
            return
        visited.add(b)
        seen.add(key("o", b))
        for m in moves("o", b):
            visit(advance("o", b, m))

    for i in cases:
        visit(replay("o", roots[i]))
    for j in range(3):
        for panel in load(old / f"o{j}.gz").values():
            for r in panel["rows"]:
                seen.add(key("o", replay("o", bytes.fromhex(r["id"]))))
    return seen


def draw(rng, seen):
    p, b = sample("o", rng, seen, set(), "end")
    seen.add(key("o", b))
    return p, b


def playout(b, p, k, opponent, seed, visits=None):
    rng = Random(seed)
    side = 1
    while legal := moves("o", b):
        if side == 1:
            pair = offers(b, p)
            if visits is not None and pair[0] != pair[1]:
                visits.append((b, p))
            a = pair[k]
        else:
            a = choose("o", b, p, opponent) if opponent < 2 else rng.choice(legal)
        b = advance("o", b, a)
        p += (a,)
        side = -side
    return side * (b.count("B") - b.count("W"))


def sign(m):
    return int(m > 0) - int(m < 0)


def probe(b, p):
    # Board-derived stream, separate from teaching. Identical random tape per pair.
    rng = Random(sha256(("coexist/probe/" + b).encode()).digest())
    pairs = []
    for _ in range(8):
        seed = rng.getrandbits(64)
        pairs.append([playout(b, p, k, 2, seed) for k in (0, 1)])
    x = []
    for ms in zip(*pairs):
        x.extend([sum(map(sign, ms)), min(ms), max(ms), sum(ms), ms.count(0)])
    diff = [v - u for u, v in pairs]
    x.extend(
        [
            sum(sign(v) - sign(u) for u, v in pairs),
            sum(diff),
            min(diff),
            max(diff),
            sum(v != 0 for v in diff),
        ]
    )
    return x
