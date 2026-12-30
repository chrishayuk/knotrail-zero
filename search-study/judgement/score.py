"""The only deployable path. A static CONTINUITY score plus a fixed-width readout."""

from journal import binary, out, use
from learn import Model, lhs, rhs
from functools import lru_cache
import numpy as np
import json
from itertools import combinations

names = ["frozen", "additive", "interactive", "conditional", "arbitration"]
atoms = []
for h in range(3):
    for kind, path, prefix in [
        ("base", use.parent / f"iv/results/{671104 + h}/4-1.policy", "move-term "),
        ("consumer", use / f"results/policy-{h}.txt", "1 "),
    ]:
        atoms.extend(
            (h, kind, i)
            for i in range(
                sum(r.startswith(prefix) for r in path.read_text().splitlines())
            )
        )
order = np.random.default_rng(679000).permutation(len(atoms))
contexts = [
    "always",
    "first_half",
    "second_half",
    "last_quarter",
    "before_last",
    "parent_leads",
    "parent_trails",
    "base_leads",
    "base_trails",
    "static_leads",
    "static_trails",
]
duels = list(combinations(range(5), 2))
first_duel = len(contexts)
contexts += [f"leader_{i}_vs_{j}" for i, j in duels]


@lru_cache(None)
def model(k):
    return Model(f"fit-{k}")


def raw(states):
    return "".join(f"{a} {b}\n" for a, b in states).encode()


class Batch:
    def __init__(self, k, states):
        data = np.frombuffer(
            binary("evidence", k, raw(states)),
            dtype=[("row", "<f8", 8), ("flags", "u1", len(atoms))],
        )
        mat = data["row"].copy()
        self.z = z = mat[:, 2:]
        self.moves = mat[:, 1].astype(int)
        self.starts = start = []
        i = 0
        for _ in states:
            start.append(i)
            i += int(mat[i, 0])
        assert i == len(z)
        self.starts = start = np.array(start)
        self.sizes = np.diff(np.r_[start, i])
        self.group = g = np.repeat(np.arange(len(start)), self.sizes)
        phase = np.array([(a | b).bit_count() / 64 for a, b in states])[g, None]
        leaders = z == np.maximum.reduceat(z, start, axis=0)[g]
        sig = np.column_stack((z, leaders))
        board = np.column_stack(
            (sig, z[:, lhs] * z[:, rhs], sig * phase, sig * phase**2)
        )
        extra = np.column_stack(
            (
                z**3,
                sig * (phase > 0.5),
                sig * (phase > 0.75),
                z[:, 0] * phase[:, 0] ** 3,
            )
        )
        m = model(k)
        self.base = s = (
            z[:, 0]
            + np.einsum("ij,j->i", board, m.w)
            + np.einsum("ij,j->i", extra, m.extra)
        )
        heads = np.column_stack(
            (leaders[:, [0, 1, 4, 5]], s == np.maximum.reduceat(s, start)[g])
        ).astype(np.int8)
        p = phase[:, 0]
        self.context = np.column_stack(
            (
                np.ones(i, np.int8),
                p <= 0.5,
                p > 0.5,
                p > 0.75,
                p <= 0.75,
                *[v for j in [0, 1, 4] for v in (heads[:, j], 1 - heads[:, j])],
                *[heads[:, j] - heads[:, other] for j, other in duels],
            )
        )
        self.flags = np.column_stack((data["flags"][:, order], np.ones(i, np.uint8)))

    def features(self, rules):
        a, b, g = np.asarray(rules, dtype=int).T
        return (self.flags[:, a] * self.flags[:, b]).astype(np.int8) * self.context[
            :, g
        ]

    def logits(self, config):
        rules, weights = config
        return self.base + np.einsum("ij,j->i", self.features(rules), weights)

    def slices(self):
        return [slice(a, a + b) for a, b in zip(self.starts, self.sizes, strict=True)]

    def predictions(self, k):
        return np.array([self.base, *[self.logits(x) for x in fitted(k)]])


@lru_cache(None)
def fitted(k):
    return json.loads((out / f"models-{k}.json").read_text())
