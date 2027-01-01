"""Independent Python WDL verification, using the dictionary-board rules."""

from shared import out, table
from games import replay
from rounds import options, apply, state
from compare import sym
from streams import unpack
from functools import lru_cache
import csv
import numpy as np


@lru_cache(100000)
def solve(cells):
    b = {i: x for i, x in enumerate(cells) if x}
    legal = options(b, 1)
    if legal:
        ans = -1
        for a in legal:
            ans = max(ans, after(b, a))
            if ans == 1:
                break
        return ans
    if options(b, -1):
        return -solve(tuple(-x for x in cells))
    return int(np.sign(sum(cells)))


def after(b, a):
    p = b.copy()
    apply(p, 1, a)
    return -solve(tuple(-p.get(i, 0) for i in range(64)))


names = "Direct Guided Value Champion Consolidated".split()
seen = set()
for tag in ["uniform", "shift"] + [
    f"batch-{k}-{t}" for k in range(3) for t in range(5)
]:
    pos, _ = unpack(tag)
    seen.update(sym(*p) for p in pos)
hits = []
for row in csv.DictReader((out / "ot-exam.csv").open()):
    path = [m if m < 64 else -1 for m in bytes.fromhex(row["path"])]
    b, side = replay(8, path)
    key = sym(*state(b, side))
    assert key not in seen
    seen.add(key)
    b = {i: side * s for i, s in b.items()}
    assert len(b) == 58
    d = list(map(int, row["exact"].split()))
    values = dict(zip(d[::2], d[1::2]))
    assert {a: after(b, a) for a in options(b, 1)} == values
    result = [int(values[int(row[name])] == max(values.values())) for name in names]
    assert result == [int(row["hit" + name]) for name in names]
    hits.append(result)
h = np.array(hits, dtype=int)
assert h.shape == (1024, 5)
rows = []
for name, y in zip(names, h.T):
    d = y - h[:, 0]
    e = 196 * d.std(ddof=1) / np.sqrt(len(d))
    rows.append(
        [
            name,
            len(y),
            y.sum(),
            round(y.mean() * 100, 2),
            sum(d > 0),
            sum(d < 0),
            round(100 * d.mean() - e, 2),
            round(100 * d.mean() + e, 2),
        ]
    )
table("ot-optimal.csv", "player n correct pct fixed spoiled delta_low delta_high", rows)
print("All six-empty legal responses match the second evaluator.")
