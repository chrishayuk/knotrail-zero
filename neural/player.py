"""Independent Connect Four player. No Knotrail imports, game data or solver."""

from math import sqrt
from time import process_time

import numpy as np
import torch
from torch import nn

SIZES = {"XS": (32, 2), "S": (64, 4), "M": (128, 8)}
torch.set_num_threads(1)


def conv(c, n, k=3):
    return nn.Sequential(
        nn.Conv2d(c, n, k, padding=k // 2, bias=False), nn.BatchNorm2d(n)
    )


class Block(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.layers = nn.Sequential(conv(c, c), nn.ReLU(), conv(c, c))

    def forward(self, x):
        return torch.relu(x + self.layers(x))


class Network(nn.Module):
    def __init__(self, size):
        super().__init__()
        c, n = SIZES[size]
        self.body = nn.Sequential(conv(2, c), nn.ReLU(), *(Block(c) for _ in range(n)))
        self.policy = nn.Sequential(
            conv(c, 2, 1), nn.ReLU(), nn.Flatten(), nn.Linear(84, 7)
        )
        self.value = nn.Sequential(
            conv(c, 1, 1),
            nn.ReLU(),
            nn.Flatten(),
            nn.Linear(42, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Tanh(),
        )

    def forward(self, x):
        h = self.body(x)
        return self.policy(h), self.value(h).flatten()


def load(size, file):
    m = Network(size)
    with np.load(file, allow_pickle=False) as params:
        m.load_state_dict({k: torch.from_numpy(v) for k, v in params.items()})
    return m.eval().to(memory_format=torch.channels_last)


# Seven bits per column with a sentinel row, always viewed by the next player.
BITS = np.array([1 << (7 * c + r) for r in range(6) for c in range(7)], dtype=np.int64)


def planes(boards):
    bits = np.asarray(boards, dtype=np.int64).reshape(-1, 2, 1)
    return ((bits & BITS) != 0).astype(np.float32).reshape(-1, 2, 6, 7)


def result(state):
    a, b = state
    for d in (1, 6, 7, 8):
        two = b & (b >> d)
        if two & (two >> (2 * d)):
            return -1
    return 0 if (a | b).bit_count() == 42 else None


def legal(s):
    return [c for c in range(7) if not ((s[0] | s[1]) >> (7 * c + 5)) & 1]


def play(s, c):
    a, b = s
    bit = ((a | b) + (1 << (7 * c))) & (63 << (7 * c))
    if not bit:
        raise ValueError("full column")
    return (b, a | bit)


def position(line):
    s = (0, 0)
    for c in line:
        if result(s) is not None or int(c) not in legal(s):
            raise ValueError("illegal line")
        s = play(s, int(c))
    return s


@torch.inference_mode()
def predict(net, states):
    logits, values = net(
        torch.from_numpy(planes(states)).contiguous(memory_format=torch.channels_last)
    )
    return logits.numpy(), values.tolist()


class Node:
    def __init__(self, state):
        self.s = state
        self.n = 0
        self.w = 0.0
        self.children = {}
        self.z = result(state)

    def expand(self, logits, rng=None):
        cols = legal(self.s)
        p = logits[cols]
        p = np.exp(p - p.max())
        p /= p.sum()
        if rng is not None:
            p = 0.75 * p + 0.25 * rng.dirichlet([1.4] * len(cols))
        self.prior = dict(zip(cols, p.tolist()))

    def descend(self):
        bonus = 1.5 * sqrt(self.n)
        best = -float("inf")
        for a, p in self.prior.items():
            v = self.children.get(a)
            score = bonus * p if v is None else -v.w / v.n + bonus * p / (1 + v.n)
            if score > best:
                best, move = score, a
        if move not in self.children:
            self.children[move] = Node(play(self.s, move))
        return self.children[move]

    def visits(self):
        return [self.children[c].n if c in self.children else 0 for c in range(7)]

    def choice(self):
        if not self.children:
            return max(self.prior, key=self.prior.get)
        return max(
            self.children,
            key=lambda m: (
                self.children[m].n,
                -self.children[m].w / self.children[m].n,
                -m,
            ),
        )


def search(net, states, sims, rng=None, deadline=None):
    """One path per independent game per batch. Simulation one expands the root."""
    roots = [Node(s) for s in states]
    if any(r.z is not None for r in roots):
        raise ValueError("terminal")
    for i in range(max(1, sims)):
        paths = []
        leaves = []
        for root in roots:
            path = [root]
            while hasattr(path[-1], "prior"):
                path.append(path[-1].descend())
            paths.append(path)
            if path[-1].z is None:
                leaves.append(path[-1])
        if leaves:
            logits, values = predict(net, [v.s for v in leaves])
            for v, p, z in zip(leaves, logits, values):
                v.expand(p, rng if i == 0 else None)
                v.estimate = z
        for path in paths:
            v = path[-1]
            z = v.z if v.z is not None else v.estimate
            for v in reversed(path):
                v.w += z
                v.n += 1
                z = -z
        if deadline is not None and i >= 1 and process_time() >= deadline:
            break
    return roots
