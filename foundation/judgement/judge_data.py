"""Same frozen execution path across all rankings. No outcomes in the input view."""

import sys
from functools import lru_cache
from pathlib import Path
import numpy as np

sys.path.insert(0, "foundation/ancestry")
from origins import fetch, g as g
from authority import context, decide
from world import replay, moves

out = Path("foundation/judgement/results")
lab = Path("work/judgement")
arms = ("reuse", "cross", "independent", "larger")
seeds = (7734001, 7734002)


@lru_cache
def source(h):
    m = fetch(f"model{h}") if h < 6 else g.load(out / f"suffix{h}.gz")
    ids = m["paths"]["8"]["cross"]
    first = m["nodes"][ids[0]]
    deployed = [m["nodes"][i] for i in ids[1:]]
    folds = {}
    for link in first["origin"]:
        label = [m["nodes"][k] for k in link["labels"]]
        assert set(link["groups"]).isdisjoint(label[0]["closure"])
        for root in link["groups"]:
            folds[root] = label
    return deployed, folds, first


@lru_cache(maxsize=65536)
def features(prefix, n, gap, vote, distance, a, b):
    position = replay("o", prefix)
    assert position.count(".") == n and a != b and {a, b} <= set(moves("o", position))
    cell = context((0, 0, 0, n, gap, vote, distance, 0, 0))
    fields = [(cell >> i) & 1 for i in range(4)]
    fields += [(n - 28) / 12, gap / (gap + 100000), distance / (distance + 250000)]
    for square in (a, b):
        near = [0] * 4
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if dx == dy == 0:
                    continue
                x, y = square % 8 + dx, square // 8 + dy
                near[
                    ".BW".index(position[8 * y + x]) if 0 <= x < 8 and 0 <= y < 8 else 3
                ] += 1
        fields.extend(v / 8 for v in near)
    return fields


def rows(panel):
    for r, (root, pairs) in enumerate(panel):
        for i, pair in enumerate(pairs):
            for seat, s in enumerate(pair):
                if len(s) > 1:
                    path, _, ply, *inputs = s[0]
                    x = features(bytes.fromhex(path[: 2 * ply]), *inputs)
                    yield r, root, i, seat, x, s


def training(h, arm):
    deployed, folds, first = source(h)
    blocks = {"reuse": [0], "cross": [0], "independent": [1], "larger": range(1, 8)}[
        arm
    ]
    panel = (
        [entry for b in blocks for entry in fetch(f"h{h}b{b}")]
        if h < 6
        else g.load(out / f"teach{h}.gz")
    )
    if arm in ("independent", "larger"):
        assert set(r for r, _ in panel).isdisjoint(first["closure"])
    records = []
    for _, root, i, seat, x, s in rows(panel):
        label = folds[root] if arm == "cross" else deployed
        j = 1 + decide(s[1:], label)
        records.append((root, i, seat, x, (s[j][1] - s[0][1]) / 2, label[0]["scope"]))
    if arm == "cross":
        assert (
            len(records) == first["rows"]
            and sum(z[4] for z in records) == first["margin"]
        )
    return records


def sigmoid(v):
    return 1 / (1 + np.exp(-np.clip(v, -40, 40)))


def scores(models, x):
    result = {"confidence": -x[:, 5]}
    cell = x[:, :4].astype(int) @ np.array([1, 2, 4, 8])
    for arm, model in models.items():
        result[arm + "/learn"] = np.array(model["learn"]["values"])[cell]
        for name, w in model["heads"].items():
            mat = np.asarray(w)
            z = x[:, : len(mat) - 1] @ mat[:-1] + mat[-1]
            if name == "split":
                pred = sigmoid(z[:, 0]) - sigmoid(z[:, 1])
            else:
                pred = z[:, 0]
            result[arm + "/" + name] = np.round(pred, 10)
    assert all(np.all(np.isfinite(s)) for s in result.values())
    return result
