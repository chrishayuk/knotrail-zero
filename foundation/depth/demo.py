"""Render actual frozen policies against every legal reply. No solver inputs to player."""

from exam import *
from review import data
import json

example = data("eight")[152]
start = replay(example["root"])
meta = read(out / "winning.gz")["transfer"][152]
assert meta["root"] == example["root"] and meta["proposals"] == [58, 60, 58]


@lru_cache(None)
def optimal(b):
    return max(-optimal(play(b, m)) for m in moves(b)) if moves(b) else margin(b)


values = {m: -optimal(play(start, m)) for m in moves(start)}
assert values == {5: -14, 23: 22, 32: -8, 58: -8, 60: -8}
players = read(out / "t-freeze.gz")
nodes = []
seen = {}


def visit(b, ours, chain):
    state = b if ours else b[::-1]
    text = "".join(
        "X" if state[0] >> j & 1 else "O" if state[1] >> j & 1 else "."
        for j in range(64)
    )
    ms = moves(b)
    if ms and ours:
        ms = [pick(b, chain)]
    links = {m: visit(play(b, m), not ours, chain) for m in ms}
    worst = min(nodes[v][3] for v in links.values()) if links else margin(state)
    key = text, ours, tuple(links.items())
    if key not in seen:
        seen[key] = len(nodes)
        nodes.append([text, ours, links, worst])
    return seen[key]


paths = []
for h, p in enumerate(players):
    root = {}
    for name, model in {"6": p["inherit"][:3], **p}.items():
        chain = encode(model)
        assert tree(start, chain) == example["data"][h][name]
        root[name] = visit(start, True, chain)
        assert (nodes[root[name]][3] > 0) == bool(example["data"][h][name][1])
    paths.append(root)
js = json.dumps([nodes, paths, values], separators=(",", ":"))
html = (here / "layout.html.in").read_text().replace("/*DATA*/", js)
(here / "Board152.html").write_text(html)
print(len(nodes), len(html), [nodes[p["inherit"]][3] for p in paths])
