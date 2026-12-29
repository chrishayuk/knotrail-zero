"""Check the composed win by an independent, standalone column referee."""

import csv
import json
import sys
from pathlib import Path

out = Path("search-study/iii/records/compose")
filename = out / "witness.json"
proofs = {}
with (out / "proofs.csv").open() as f:
    for r in csv.DictReader(f):
        proofs.setdefault(r["position"], {})[r["arm"]] = (r["outcome"], r["refutation"])
root = next(
    s
    for s, p in proofs.items()
    if p["step1"][0] == "W" and all(p[k][0] != "W" for k in ["entry", "left", "right"])
)


def position(s):
    b = [""] * 7
    for i, a in enumerate(map(int, s)):
        assert 0 <= a < 7 and len(b[a]) < 6
        b[a] += "XO"[i % 2]
    return tuple(b)


def result(s):
    b = position(s)
    for i, c in enumerate(b):
        for j, x in enumerate(c):
            for dx, dy in [(0, 1), (1, 1), (1, -1), (1, 0)]:
                if all(
                    i + k * dx < 7
                    and 0 <= j + k * dy < len(b[i + k * dx])
                    and b[i + k * dx][j + k * dy] == x
                    for k in range(1, 4)
                ):
                    return x
    return "D" if len(s) == 42 else ""


assert all(not result(root[:i]) for i in range(1, len(root) + 1))
keys = ["entry", "left", "right", "step1"]
win = "XO"[len(root) % 2]
if "build" in sys.argv:
    sys.argv.pop()
    from qualify import moves, plans

    export = {
        "root": root,
        "rules": {k: plans[k] for k in keys},
        "refutations": {},
        "nodes": {},
    }
    for key in keys[:-1]:
        z, line = proofs[root][key]
        assert moves(
            plans[key], [root + line[:j] for j in range(0, len(line), 2)]
        ).tolist() == list(map(int, line[::2]))
        export["refutations"][key] = line
    queue = {position(root): root}
    while queue:
        layer = list(queue.values())
        actions = [moves(plans[k], layer).tolist() for k in keys]
        queue = {}
        for s, cols in zip(layer, zip(*actions, strict=True), strict=True):
            export["nodes"][s] = list(cols)
            next_s = s + str(cols[-1])
            if result(next_s):
                continue
            for c, t in enumerate(position(next_s)):
                if len(t) == 6:
                    continue
                child = next_s + str(c)
                assert not result(child)
                queue.setdefault(position(child), child)
    text = json.dumps(export, indent=1) + "\n"
    if filename.exists():
        assert text == filename.read_text()
    else:
        filename.write_text(text)
record = json.loads(filename.read_text())
assert root == record["root"] and record["rules"]["step1"] == [[48, 2, 102]]
for k in keys[:-1]:
    suffix = record["refutations"][k]
    assert suffix == proofs[root][k][1]
    end = root + suffix
    assert all(not result(end[:i]) for i in range(len(root), len(end)))
    assert result(end) in ("D", "OX"[len(root) % 2])
lookup = {position(s): cols for s, cols in record["nodes"].items()}
seen = set()


def check(s):
    b = position(s)
    seen.add(b)
    choices = lookup[b]
    assert len(choices) == 4 and all(0 <= a < 7 and len(b[a]) < 6 for a in choices)
    after = s + str(choices[-1])
    if result(after):
        assert result(after) == win
        return 1
    total = 0
    for c, t in enumerate(position(after)):
        if len(t) == 6:
            continue
        child = after + str(c)
        assert not result(child)
        total += check(child)
    assert total > 0
    return total


lines = check(root)
assert len(seen) == len(record["nodes"]) == 193
# Rust memoises only positions that required recursion. Immediate
# finishes are checked again when another path reaches the same state.
calls = 1
memo = set()


def recount(s):
    global calls
    key = position(s)
    if key in memo:
        return
    after = s + str(lookup[key][-1])
    if result(after):
        return
    memo.add(key)
    for c, t in enumerate(position(after)):
        if len(t) < 6:
            child = after + str(c)
            if position(child) not in memo:
                calls += 1
                recount(child)


recount(root)
assert calls == 213
print(
    root,
    win,
    "unique decisions",
    len(seen),
    "terminal paths",
    lines,
    "choice vector",
    lookup[position(root)],
)
for k, line in record["refutations"].items():
    first = next(
        j
        for j in range(0, len(line), 2)
        if lookup[position(root + line[:j])][-1] != int(line[j])
    )
    print(
        k,
        "after",
        line[:first],
        "new choice",
        lookup[position(root + line[:first])][-1],
    )
