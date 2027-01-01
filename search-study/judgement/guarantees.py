"""Exact retrospective test. Every opponent reply and every tied player move count."""

from journal import table, save
from score import Batch, names
from inspect_pair import witness
from rounds import state
from compare import interval, sym
from games import game, replay
from convert import apply, choices
import numpy as np
import random
import json


def tree(b, s, queries):
    ops = choices(b, s)
    if not ops:
        if not choices(b, -s):
            return sum(b.values())
        return tree(b, -s, queries)
    key = None
    if s == 1 and len(ops) > 1:
        key = state(b, 1)
        queries[key] = None
    return s, key, {m: tree(apply(b, s, m), -s, queries) for m in ops}


def worst(node, readout):
    if isinstance(node, int):
        return np.full(len(names) + 2, node)
    s, key, children = node
    values = np.array([worst(child, readout) for child in children.values()])
    if s < 0 or key is None:
        return values.min(0)
    ms, eligible = readout[key]
    assert list(children) == ms.tolist()
    result = np.where(eligible.T, values, 65).min(0)
    result[-1] = values[:, -1].max()
    return result


def main():
    rng = random.Random(679501)
    roots = []
    boards = []
    seen = set()
    for _ in range(2000):
        path = game(8, rng, False)
        if not path:
            continue
        b, s = replay(8, path)
        key = sym(*state(b, s))
        if key in seen:
            continue
        seen.add(key)
        roots.append(path)
        boards.append({a: c * s for a, c in b.items()})
        if len(roots) == 768:
            break
    assert len(roots) == 768
    save("roots.json", json.dumps(roots) + "\n")
    queries = {}
    trees = [tree(b, 1, queries) for b in [*boards, witness()[0]]]
    records = []
    for k in range(3):
        lookup = {}
        positions = list(queries)
        for i in range(0, len(positions), 2048):
            chunk = positions[i : i + 2048]
            d = Batch(k, chunk)
            scores = np.vstack((d.z[:, 0], d.predictions(k), np.zeros(len(d.moves))))
            for pos, sl in zip(chunk, d.slices(), strict=True):
                q = scores[:, sl]
                lookup[pos] = (d.moves[sl], q == q.max(1, keepdims=True))
        records.append(np.array([worst(t, lookup) for t in trees]))
    names_all = ["use", *names, "optimal"]
    table(
        "proof.csv",
        "root history " + " ".join(names_all),
        [
            [j if j < len(roots) else "witness", k, *row]
            for k, r in enumerate(records)
            for j, row in enumerate(r)
        ],
    )
    wins = np.array(records)[:, :-1] > 0
    assert (wins[:, :, :-1] <= wins[:, :, [-1]]).all()
    base = wins[:, :, 1]
    report = []
    for i, name in enumerate(names_all):
        w = wins[:, :, i]
        report.append(
            [
                name,
                w.sum(),
                (base & w).sum(),
                (~base & w).sum(),
                (base & ~w).sum(),
                *interval((w.astype(int) - base).mean(0).tolist()),
            ]
        )
    table("retention.csv", "arm forced kept acquired lost diff lo hi", report)


if __name__ == "__main__":
    main()
