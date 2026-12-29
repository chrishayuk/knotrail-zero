"""Export an offline inspection of the first clean Othello term-2 reversal."""

import json
from itertools import groupby
from pathlib import Path
import sys

from reversi_audit import root, options

here = Path(__file__).parent
model = (root / "s1024/421021.policy").read_text().splitlines()
terms = []
for row in model:
    _, w, _, *cells = row.split()
    terms.append((float(w), [tuple(map(int, c.split(","))) for c in cells]))


def classify(b, a):
    def code(dy, dx):
        x, y = a % 8 + dx, a // 8 + dy
        if not (0 <= x < 8 and 0 <= y < 8):
            return 8
        return {1: 2, -1: 4, 0: 1}[b.get(x + y * 8, 0)]

    return [
        w if all(code(y, x) & mask for y, x, mask in pattern) else 0
        for w, pattern in terms
    ]


def winner(contrib, skip):
    values = [sum(v for j, v in enumerate(vs, 1) if j != skip) for vs in contrib]
    return [i for i, v in enumerate(values) if v == max(values)]


def example():
    with Path("work/iii/othello.obs").open() as f:
        lines = (list(map(int, line.split())) for line in f)
        for key, g in groupby(lines, lambda r: r[:4]):
            game, ply, mine, theirs = key
            rows = list(g)
            actions = [r[4] for r in rows]
            if 7 not in actions:
                continue
            board = {
                i: 1 if mine >> i & 1 else -1
                for i in range(64)
                if (mine | theirs) >> i & 1
            }
            assert options(board, 1) == actions
            values = [classify(board, a) for a in actions]
            best = winner(values, 0)
            assert best == [i for i, r in enumerate(rows) if r[5] >> 7 & 1]
            without = winner(values, 2)
            if len(best) == len(without) == 1 and best != without:
                return dict(
                    game=game,
                    ply=ply,
                    board=[board.get(i, 0) for i in range(64)],
                    actions=actions,
                    contributions=values,
                    chosen=actions[best[0]],
                    removed=actions[without[0]],
                    terms=model,
                )
    raise AssertionError("no single-choice reversal")


target = root / "intervention.json"
if "build" in sys.argv:
    data = example()
    if target.exists():
        assert json.loads(target.read_text()) == data
    else:
        target.write_text(json.dumps(data, indent=1) + "\n")
record = json.loads(target.read_text())
board = {i: v for i, v in enumerate(record["board"]) if v}
actions = record["actions"]
assert options(board, 1) == actions and record["terms"] == model
values = [classify(board, a) for a in actions]
assert values == record["contributions"]
assert winner(values, 0) == [actions.index(record["chosen"])]
assert winner(values, 2) == [actions.index(record["removed"])]
assert record["chosen"] == 7 and record["removed"] != 7
print(
    "game, ply, intact, deletion",
    *(record[k] for k in ("game", "ply", "chosen", "removed")),
)
html = (
    (here / "term-view.html.in")
    .read_text()
    .replace("/*record*/", json.dumps(record, separators=(",", ":")))
)
page = here / "term-view.html"
if "build" in sys.argv:
    page.write_text(html)
else:
    assert page.read_text() == html
