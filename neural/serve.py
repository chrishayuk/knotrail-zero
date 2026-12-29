"""Local, line-delimited JSON interface for Zero Arena. Models never leave this process."""

import json
from pathlib import Path
import sys
import time
from collections import deque

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from player import load, position, search, SIZES  # noqa: E402


def think(net, line, budget):
    if budget not in (0, 16, 100, 300, 1000, 3000, 10000) or len(line) > 42:
        raise ValueError("Invalid match request")
    start = time.perf_counter()
    root = search(net, [position(line)], budget)[0]
    moves = []
    for c, p in root.prior.items():
        node = root.children.get(c)
        moves.append(
            dict(
                move=c,
                visits=node.n if node else 0,
                value=(-node.w / node.n if node else 0.0) if budget else p,
            )
        )
    # Breadth first so a branch is always shown after its parent.
    q = deque([(root, "")])
    tree = []
    positions = 0
    while q:
        node, path = q.popleft()
        positions += 1
        if path and len(tree) < 260:
            tree.append(dict(path=path, visits=node.n, value=-node.w / node.n))
        for c, v in sorted(node.children.items(), key=lambda kv: -kv[1].n):
            q.append((v, path + str(c)))
    n = root
    best_line = ""
    while n.children:
        c = n.choice()
        best_line += str(c)
        n = n.children[c]
    return dict(
        simulations=budget,
        positions=positions,
        best=root.choice(),
        value=root.w / root.n,
        line=best_line,
        moves=moves,
        tree=tree,
        microseconds=int(1e6 * (time.perf_counter() - start)),
    )


def main():
    active = {}
    for line in sys.stdin:
        try:
            size, moves, budget = json.loads(line)
            if size not in SIZES:
                raise ValueError("Unknown player")
            if size not in active:
                active[size] = load(size, HERE / f"{size}.npz")
            print(
                json.dumps(think(active[size], moves, budget), allow_nan=False),
                flush=True,
            )
        except Exception as error:
            print(json.dumps({"error": str(error)}), flush=True)


if __name__ == "__main__":
    main()
