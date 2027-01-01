"""Current-board execution. No transitions, rollouts or labels."""

import struct
from functools import lru_cache
from logbook import call, out
from score import Batch, raw, atoms, order
import numpy as np

names = [
    "frozen",
    "local",
    "pooled",
    "global",
    "relative",
    "located",
    "repeat",
    "blind",
    "once",
]
N = len(atoms)
WIDTH = 24
assert N == 254


def maps(boards):
    return np.frombuffer(call("maps", raw(boards)), dtype="<u8").reshape(len(boards), N)


def encode(b, field, upto=None):
    data = bytearray()
    for x, sl in zip(field, b.slices(), strict=True):
        if upto is not None and sl.start >= upto:
            break
        data.extend(x.tobytes())
        data.append(sl.stop - sl.start)
        data.extend(b.moves[sl].astype(np.uint8).tobytes())
    return data


def evaluate(data, rules):
    rules = np.asarray(rules, dtype=np.uint8)
    assert rules.ndim == 2 and rules.shape[1] == 8
    payload = struct.pack("<I", len(rules)) + rules.tobytes() + data
    return np.frombuffer(call("scan", payload), dtype=np.uint8).reshape(-1, len(rules))


def pack(rules, weights):
    assert np.shape(rules) == (WIDTH, 8)
    return np.asarray(rules, np.uint8).tobytes() + np.asarray(weights, "<f8").tobytes()


@lru_cache(None)
def programs(k):
    allrules = []
    weights = []
    for name in names[1:7]:
        payload = (out / f"{k}-{name}.bin").read_bytes()
        assert len(payload) == WIDTH * 16
        allrules.append(
            np.frombuffer(payload, dtype=np.uint8, count=WIDTH * 8).reshape(-1, 8)
        )
        weights.append(np.frombuffer(payload, dtype="<f8", offset=WIDTH * 8))
        assert (allrules[-1][:, 0] == len(allrules) - 1).all(), name
        if name == "pooled":
            assert sorted(allrules[-1][:, 6]) == list(range(WIDTH))
    for src, op in [(4, 6), (5, 4)]:
        new = allrules[src].copy()
        new[:, 0] = op
        allrules.append(new)
        weights.append(weights[src])
    return np.array(allrules), np.array(weights)


class Address(Batch):
    def __init__(self, k, boards):
        super().__init__(k, boards)
        self.field = maps(boards)
        assert np.array_equal(
            ((self.field[self.group] >> self.moves.astype(np.uint64)[:, None]) & 1)[
                :, order
            ],
            self.flags[:, :-1],
        )
        self.data = encode(self, self.field)

    def predictions(self, k):
        rules, w = programs(k)
        mat = evaluate(self.data, rules.reshape(-1, 8)).reshape(
            len(self.moves), -1, WIDTH
        )
        y = np.einsum("ijk,jk->ji", mat, w) / 64
        return np.vstack((self.base, self.base + y))
