"""Test two previously selected learner seeds on four other histories."""

import csv
import gzip
import random
import subprocess
import sys

import numpy as np
from reversi_audit import root, sym, check, flipped, options, interval, save


def key(b):
    return sym(*(sum(1 << i for i, v in b.items() if v == s) for s in [1, -1]))


def initial():
    return {28: 1, 35: 1, 27: -1, 36: -1}


def place(b, side, move):
    changes = flipped(b, side, move)
    assert changes
    for p in changes + [move]:
        b[p] = side


seeds = [421021, 421022, 421023, 421081, 421082, 421083]
seen = set()
for seed in seeds:
    lines = (root / f"s1024/{seed}.exposures").read_text().splitlines()
    for line in lines:
        a, b = map(int, line.split())
        assert not (a & b) and (a | b).bit_count() == 20
        seen.add(sym(a, b))
previous = set()
for r in csv.DictReader((root / "s1024/confirmation.csv").open()):
    previous.add(r["line"][:32])
assert len(previous) == 256
for prefix in previous:
    board = initial()
    for j, m in enumerate(bytes.fromhex(prefix)):
        place(board, (-1) ** j, m)
    seen.add(key(board))
rng = random.Random(421097)
starts = {}
while len(starts) < 128:
    seq = []
    board = initial()
    for j in range(16):
        side = (-1) ** j
        moves = options(board, side)
        if not moves:
            break
        move = rng.choice(moves)
        place(board, side, move)
        seq.append(move)
    if len(seq) < 16 or (not options(board, 1) and not options(board, -1)):
        continue
    k = key(board)
    if k in seen:
        continue
    seen.add(k)
    starts[256 + len(starts)] = bytes(seq).hex()
path = root / "generalise.csv.gz"
if "run" in sys.argv:
    raw = subprocess.check_output(
        ["work/iii/port/play", "generalise", "1024"],
        input="".join(f"{k} {s}\n" for k, s in starts.items()).encode(),
    )
    if path.exists():
        assert gzip.decompress(path.read_bytes()) == raw
    else:
        path.write_bytes(gzip.compress(raw, mtime=0))
pts = np.full((6, 2, 128, 2), -1)
with gzip.open(path, "rt") as f:
    for n, k, seat, i, z, line in csv.reader(f):
        k, seat, i, z = map(int, [k, seat, i, z])
        assert n == "16" and line.startswith(starts[k]) and check(line, seat, None) == z
        loc = (*divmod(i, 2), k - 256, seat)
        assert pts[loc] == -1
        pts[loc] = z
assert pts.min() >= 0
points = pts.sum(axis=3) * 25
summary = []
for seed, (a, b) in zip(
    seeds + ["other_four", "selected"],
    [*points, points[[0, 1, 3, 5]].mean(axis=0), points[[2, 4]].mean(axis=0)],
    strict=True,
):
    summary.append(
        [
            seed,
            *interval(a.tolist()),
            *interval(b.tolist()),
            *interval((a - b).tolist()),
        ]
    )
save("generalise.csv", "history seed23 lo23 hi23 seed82 lo82 hi82 diff lo hi", summary)
