"""Stand-alone notebook helpers. Square indices are zero-based, A1 first."""

from functools import lru_cache
from audit import out, panel, read


def sq(n):
    return "pass" if n == 64 else chr(65 + n % 8) + str(1 + n // 8)


@lru_cache(None)
def place(board, side, a):
    if board[a] != ".":
        return None
    other = "O" if side == "X" else "X"
    flip = []
    for dx, dy in [
        (1, 0),
        (-1, 0),
        (0, 1),
        (0, -1),
        (1, 1),
        (-1, -1),
        (1, -1),
        (-1, 1),
    ]:
        x, y = a % 8 + dx, a // 8 + dy
        line = []
        while 0 <= x < 8 and 0 <= y < 8:
            p = y * 8 + x
            if board[p] == side:
                flip.extend(line)
                break
            if board[p] != other:
                break
            line.append(p)
            x += dx
            y += dy
    if not flip:
        return None
    b = list(board)
    for p in [a] + flip:
        b[p] = side
    return "".join(b)


@lru_cache(None)
def options(board, side):
    return {a: t for a in range(64) if (t := place(board, side, a))}


@lru_cache(None)
def solve(board, side="X", skip=False):
    choices = options(board, side)
    other = "O" if side == "X" else "X"
    if choices:
        values = [solve(next_board, other) for next_board in choices.values()]
        return (max if side == "X" else min)(values)
    if skip:
        return board.count("X") - board.count("O")
    return solve(board, other, True)


def check():
    for d in read("examples.json"):
        b = d["runs"]["3"]["states"][0]
        assert d["optimal"] == {
            sq(a): solve(child, "O") for a, child in options(b, "X").items()
        }
        for r in d["runs"].values():
            s = b
            for j, a in enumerate(r["line"]):
                moves = options(s, "XO"[j % 2])
                if a == 64:
                    assert not moves and options(s, "OX"[j % 2])
                else:
                    s = moves[a]
                assert r["states"][j + 1] == s
            assert not options(s, "X") and not options(s, "O")
            assert r["margin"] == s.count("X") - s.count("O")
    print("Example grids, terminal lines and perfect first-move values matched")


if __name__ == "__main__":
    check()
