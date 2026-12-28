"""Re-score spent first-divergence boards from the portable policy files."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from sys import argv
import json

spec = spec_from_file_location("audit", Path(__file__).with_name("symmetry-audit.py"))
audit = module_from_spec(spec)
spec.loader.exec_module(audit)
out = audit.out
work = Path(argv[2]) if len(argv) > 2 else Path("work/symmetry")
spent = [tuple(map(int, l.split())) for l in (work / "spent").read_text().splitlines()]
assert len(spent) == 2400


def board(mine, theirs):
    return [[2 if mine >> (8*y+x) & 1 else 4 if theirs >> (8*y+x) & 1 else 1
             for x in range(7)] for y in range(6)]


def evaluate(b, patterns, weights, cell):
    def content(x, y):
        return b[y][x] if 0 <= x < 7 and 0 <= y < 6 else 8
    values = [[None]*7 for _ in range(5)]
    for x in range(7):
        y = next((j for j in range(6) if b[j][x] == 1), None)
        if y is None:
            continue
        active = [i for i, t in enumerate(patterns)
                  if all(content(x+dx, y+dy) & mask for dy, dx, mask in t)]
        for scores, w in zip(values, weights, strict=True):
            scores[x] = sum(w[i] for i in active if i < len(w))
    best = [v.index(max(z for z in v if z is not None)) for v in values]
    # Below 1056 A+B takes the base move. Its exact voter mask is encoded
    # in the bottom five bits. Other addresses can route to extra proposals.
    mask = cell % 32
    move = best[next(j for j in range(5) if mask & (1 << j))]
    assert sum(1 << i for i, a in enumerate(best) if a == move) == mask
    return dict(scores=values, moves=best, move=move, cell=cell)


examples = []
for s in audit.seeds:
    patterns, weights = audit.templates(s)
    for row in audit.rows(f"breaks-{s}"):
        i, step, _, _, _, left, right, offer, _, _, _, _, fix = map(int, row)
        if step != 1 or max(left, right) >= 1056:
            continue
        b = board(*spent[i])
        a = evaluate(b, patterns, weights, left)
        r = evaluate([line[::-1] for line in b], patterns, weights, right)
        assert 6-a["move"] != r["move"] and offer == int(6-a["move"] in r["moves"])
        mirror = tuple(sum(1 << (8*y+6-x) for y, line in enumerate(b)
                           for x, v in enumerate(line) if v == color) for color in (2, 4))
        assert spent[i] != mirror
        examples.append(dict(seed=s, root=i, board=b, left=a, right=r, offer=offer, fix=fix,
                             reverse=spent[i] > mirror))
examples.sort(key=lambda e: (-e["fix"], e["offer"], e["seed"], e["root"]))
template = Path(__file__).with_name("symmetry-view.html").read_text()
(out / "explorer.html").write_text(template.replace("__EXAMPLES__", json.dumps(examples, separators=(",", ":"))))
print(len(examples), "verified examples")
