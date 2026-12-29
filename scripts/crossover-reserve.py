"""Commit to unseen eight-ply starts without solving them or consulting any player."""

import hashlib
import random
import json
from pathlib import Path

base = Path("results/crossover")


def key(s):
    board = [""] * 7
    for i, c in enumerate(s):
        board[int(c)] += "AB"[i % 2]
    return tuple(min(board, board[::-1]))


def valid(s):
    b = [[] for _ in range(7)]
    for i, c in enumerate(map(int, s)):
        y = len(b[c])
        if y >= 6:
            return False
        b[c].append(i % 2)

        def same(x, r):
            return 0 <= x < 7 and 0 <= r < len(b[x]) and b[x][r] == i % 2

        if i >= 6 and any(
            all(same(c + j * dx, y + j * dy) for j in range(k, k + 4))
            for dx, dy in [(0, 1), (1, 1), (1, 0), (1, -1)]
            for k in range(-3, 1)
        ):
            return False
    return True


used = {
    key(s[:6])
    for s in (base / "reference-games.txt").read_text().splitlines()[0].split()[8:]
}
used.update(
    key(s) for s in Path("results/challenge/openings.txt").read_text().splitlines()[1:]
)
used.update(
    key("".join(str(int(c) - 1) for c in s))
    for s in Path("results/championship/openings.txt").read_text().splitlines()[1:]
)
used.update(
    key(s.split()[1])
    for s in (base / "opening.txt").read_text().splitlines()[1:]
    if len(s.split()[1]) == 6
)
rows = json.loads(Path("work/crossover/pons.json").read_text())["positions"]
used.update(key(r["moves"]) for r in rows if r["depth"] in (6, 8))
rng = random.Random(247008)
held = []
while len(held) < 256:
    s = "".join(str(rng.randrange(7)) for _ in range(8))
    if not valid(s) or key(s[:6]) in used or key(s) in used:
        continue
    used.update([key(s), key(s[:6])])
    held.append(s)
fingerprint = hashlib.sha256(("\n".join(held) + "\n").encode()).hexdigest()
print(len(held), fingerprint)
p = base / "reserve.sha256"
if p.is_file():
    assert p.read_text().strip() == fingerprint
else:
    p.write_text(fingerprint + "\n")
