"""Second rules engine and predicate interpreter for the 12 frozen depth examples."""

from pathlib import Path
import json
import gzip
from itertools import product

src = Path(__file__).resolve().parent
res = src / "evidence"
compass = [(y, x) for y, x in product((-1, 0, 1), repeat=2) if x or y]
table = json.loads((src / "v1/models/graph.json").read_text())["table"]


def sample(n, biased, story):
    moves, waves = story

    def near(p, d):
        y, x = divmod(p, n)
        dy, dx = d
        if 0 <= y + dy < n and 0 <= x + dx < n:
            return p + dy * n + dx
        return -1

    neighbours = [[near(i, d) for d in compass] for i in range(n * n)]

    def turn(board, side, p):
        assert not board[p]
        flipped = []
        for t in range(8):
            line = []
            a = neighbours[p][t]
            while a != -1 and board[a] == -side:
                line.append(a)
                a = neighbours[a][t]
            if a != -1 and board[a] == side:
                flipped.extend(line)
        if not flipped:
            return
        b = board.copy()
        b[p] = side
        for a in flipped:
            b[a] = side
        return b, flipped

    def legal(b, side):
        return [out for i, v in enumerate(b) if not v and (out := turn(b, side, i))]

    board = [0] * (n * n)
    a = (n // 2 - 1) * (n + 1)
    board[a] = board[a + n + 1] = -1
    board[a + 1] = board[a + n] = 1
    side = 1
    for m in moves:
        if m == -1:
            assert not legal(board, side) and legal(board, -side)
        else:
            assert 0 <= m < n * n
            board, _ = turn(board, side, m)
        side = -side
    assert board.count(0) == 4
    changed = set()

    def walk(b, who):
        opts = legal(b, who)
        if not opts:
            who = -who
            opts = legal(b, who)
        if not opts:
            return 1
        leaves = 0
        for alt, flips in opts:
            changed.update(flips)
            leaves += walk(alt, -who)
        return leaves

    leaves = walk(board, side)
    occupied = {p for p, v in enumerate(board) if v}
    safe = occupied - changed
    holes = [p for p, v in enumerate(board) if not v]

    def relation(p):
        y, x = divmod(p, n)
        for dy, dx, *bits in table:
            for h in holes:
                r, c = divmod(h, n)
                dist = max(abs(y - r), abs(x - c))
                if (y + dy * dist, x + dx * dist) == (r, c):
                    yield bits
                    break

    gates = {p: list(relation(p)) for p in occupied}

    def possible(p, marks):
        checks = []
        for q in neighbours[p]:
            if q == -1:
                flag = 0
            elif not board[q]:
                flag = 1
            else:
                flag = 2 + int(board[q] != board[p]) + 2 * (q in marks)
            checks.append(1 << flag)
        return [
            row
            for row in gates[p]
            if all(a & b for a, b in zip(checks, row, strict=True))
        ]

    marks = set()
    layers = [0] * len(board)
    for depth, expected in enumerate(waves, 1):
        found = {p for p in occupied - marks if not possible(p, marks)}
        assert sorted(found) == expected and found and found <= safe
        for p in found:
            layers[p] = depth
        marks.update(found)
    assert all(possible(p, marks) for p in occupied - marks)
    # Verify an actual dependence across every consecutive pair of nonempty waves.
    path = [waves[-1][0]]
    necessary = []
    for depth in range(len(waves), 1, -1):
        p = path[-1]
        a = {i for i, d in enumerate(layers) if 0 < d < depth}
        candidates = [q for q in neighbours[p] if q >= 0 and layers[q] == depth - 1]
        blockers = [q for q in candidates if possible(p, a - {q})]
        assert blockers or possible(p, a - set(candidates))
        path.append((blockers or candidates)[0])
        necessary.append(bool(blockers))
    return dict(
        n=n,
        biased=biased,
        board=board,
        layers=layers,
        permanent=sorted(safe),
        path=path[::-1],
        single=necessary[::-1],
        leaves=leaves,
    )


if __name__ == "__main__":
    stories = json.loads(gzip.decompress((res / "size-examples.gz").read_bytes()))
    examples = [sample(*x) for x in stories]
    assert examples == json.loads((src / "v1/data/inference.json").read_text())
    print(
        "Verified",
        len(examples),
        "examples. Maximum depth",
        max(max(e["layers"]) for e in examples),
    )
