import sys

sys.path[:0] = ["foundation/progressive", "foundation/depth"]
from train_bands import *
import numpy as np
import hashlib
from statistics import mean

Q = Path("foundation/rc2")
Z = Q / "results"
Y = Path("work/rc2")
Y.mkdir(parents=True, exist_ok=True)
assert __debug__


def roots(n, rng, lo, hi, seen, train=False):
    return [sample(rng, i % (hi - lo + 1) + lo, seen, train) for i in range(n)]


def terminal(s, side, policy, rival=1):
    seq = []
    while ms := moves(s):
        m = ms[0] if len(ms) == 1 else policy(s) if side == 1 else base(s, rival)
        assert m in ms
        seq.append(m)
        s = play(s, m)
        side = -side
    return [bytes(seq).hex(), side * margin(s)]


def label(s, policy, rival=1):
    row = []
    for m in moves(s):
        p, t = terminal(play(s, m), -1, policy, rival)
        row.append([bytes([m]).hex() + p, t])
    return row


def reopen_view(records):
    with tempfile.TemporaryDirectory(dir=Y) as tmp:
        return reopen(Path(tmp) / "store", records)
