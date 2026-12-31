"""Emit only excluded board identities. Keep grades and moves out of acquisition."""

from pathlib import Path
import sys

home = Path(__file__).resolve().parent
sys.path.insert(0, str(home.parent / "teachers"))
from paths import timeline, get, key
import json


def native(line):
    # Native landings stored from the side to move. An odd-length line swaps roles.
    if len(line) % 2 == 0:
        return key(line)
    columns = [0] * 7
    board = [0, 0]
    for i, c in enumerate(map(int, line)):
        board[i % 2] |= 1 << (7 * c + columns[c])
        columns[c] += 1

    def flip(u):
        return sum(((u >> (7 * i)) & 63) << (7 * (6 - i)) for i in range(7))

    a, b = board
    v = min(2 * b + a, 2 * flip(b) + flip(a)) * 0x9E3779B97F4A7C15 % (1 << 64)
    return v ^ (v >> 31)


blocked = sorted(
    native(p)
    for (p, y, b, a, t, d, v), rows in zip(timeline(), zip(*get("routes")), strict=True)
    if b == 1
    and y[a] != b == y[d]
    and all(y[x] != b == y[z] and y[m] != b for x, z, g, m in rows)
)
assert len(set(blocked)) == 23
dest = home / "results/excluded.json"
if dest.exists() and "--create" not in sys.argv:
    assert json.loads(dest.read_text()) == blocked
else:
    dest.write_text(json.dumps(blocked) + "\n")
