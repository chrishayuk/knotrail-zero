"""Two current proposals. No outcome or solver dependency in deployment."""

from evidence import out
from fetch import Address
import json
import subprocess
import numpy as np
from functools import lru_cache

names = [
    "frozen",
    "local",
    "global",
    "conflict",
    "flip",
    "retrieve",
    "trust",
    "chain",
    "broken",
    "prior",
    "blind",
]


def pairs(b):
    # Break leading ties deterministically. Forced moves get an identical pair.
    ix = np.array(
        [
            np.resize(np.argsort(-b.base[s], kind="stable"), 2) + s.start
            for s in b.slices()
        ]
    )
    return ix


class Questions:
    def __init__(self, w, h, moves, field, gap, heads):
        self.w, self.h = w, h
        self.n = field.shape[1]
        self.gap = gap
        self.heads = heads
        self.moves = moves
        self.rows = np.ascontiguousarray(
            np.column_stack(
                (moves.astype(np.uint8), field.view(np.uint8).reshape(len(gap), -1))
            ),
            dtype=np.uint8,
        )
        assert self.rows.shape == (len(gap), 2 + self.n * ((w * h + 7) // 8))

    def ask(self, rules, mask=None):
        rules = np.array(rules, dtype="<u2")
        data = self.rows if mask is None else self.rows[mask]
        if not len(data):
            return np.empty((0, len(rules)), np.int8)
        head = np.array([self.w, self.h, self.n, len(rules)], dtype="<u2")
        raw = subprocess.check_output(
            ["work/inquiry/ask"],
            input=head.tobytes() + rules.tobytes() + data.tobytes(),
        )
        return np.frombuffer(raw, np.int8).reshape(len(data), len(rules))


def from_batch(b):
    ab = pairs(b)
    top = ab[:, 0]
    heads = b.z[top][:, [0, 4, 5]] >= b.z[ab[:, 1]][:, [0, 4, 5]]
    return Questions(
        8,
        8,
        b.moves[ab],
        np.ascontiguousarray(b.field),
        b.base[top] - b.base[ab[:, 1]],
        heads,
    )


@lru_cache(None)
def models(game, k):
    return json.loads((out / f"{game}-{k}.json").read_text())


def decide(q, config, arm):
    rules = np.array(config["rules"])
    if arm == "broken":
        rules[:, 0] = 4
    if arm == "blind":
        rules[:, 0] = 5
    lookup = q.gap <= config["gate"] if arm in ("retrieve", "trust") else q.gap >= 0
    threshold = {"conflict": 0.0, "trust": config["trust"]}.get(arm, config["cut"])
    score = np.full(len(q.gap), -np.inf)
    score[lookup] = (
        0.0 if arm == "prior" else q.ask(rules, lookup) @ np.array(config["w"]) / 64
    )
    group = np.searchsorted(config["cuts"], q.gap[lookup]) * 8 + q.heads[lookup].astype(
        int
    ) @ np.array([1, 2, 4])
    score[lookup] += np.array(config["prior"])[group]
    return lookup, (score > threshold)


def key_for(arm):
    return (
        arm
        if arm in ("local", "global", "chain")
        else "chain"
        if arm == "broken"
        else "located"
    )


def choose(q, game, k):
    fitted = models(game, k)
    votes = np.zeros((len(names), len(q.gap)), bool)
    for i, arm in enumerate(names[1:], 1):
        votes[i] = decide(q, fitted[key_for(arm)], arm)[1]
    return votes


class Player(Address):
    def predictions(self, k):
        ab = pairs(self)
        swaps = choose(from_batch(self), "othello", k)
        v = np.zeros((len(names), len(self.moves)))
        for row, t in zip(v, swaps, strict=True):
            row[ab[np.arange(len(ab)), t.astype(int)]] = 1.0
        return v
