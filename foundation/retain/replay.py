"""Replay acquired strategy identities from archived VALUE observations."""

from functools import lru_cache
import sys
from pathlib import Path
from tables import read
from audit import fires

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "search-study/othello-replay")
)
from panel import apply, options, start  # noqa:E402


def square(i):
    return "pass" if i == 64 else "ABCDEFGH"[i % 8] + str(1 + i // 8)


@lru_cache(None)
def evidence(j):
    d = read(f"o{j}.gz")
    a = read(f"ablate{j}.gz")
    d["traces"].update(a["traces"])
    d["proofs"].update(a["proofs"])
    return d, read("o-fits.gz")


@lru_cache(50000)
def legal(b, t):
    return tuple(options(b, t)) or ((64,) if options(b, "BW"[t == "B"]) else ())


@lru_cache(50000)
def step(b, t, m):
    board = list(b)
    apply(board, t, m)
    return "".join(board)


@lru_cache(1024)
def board(path):
    b = "".join(start())
    for i, m in enumerate(path):
        b = step(b, "BW"[i % 2], m)
    return b


def examine(j=0, index=194, h=0, mode="learn"):
    data, fits = evidence(j)
    fit = fits[str(h)]
    path = bytes(data["paths"][index])
    stream = []
    choices = {}
    leaves = []
    counts = [0, 0, 0]

    def visit(p, b, current=None, age=0):
        turn = "BW"[len(p) % 2]
        legal_moves = legal(b, turn)
        if not legal_moves:
            leaves.append((p[len(path) :], b.count("B"), b.count("W")))
            return b.count("B") > b.count("W")
        if turn == "W":
            return all(
                visit(p + bytes([m]), step(b, turn, m), current, age)
                for m in legal_moves
            )
        a, x = data["traces"][p.hex()]
        assert set(a) <= set(legal_moves)
        if x is None:
            assert a == [64, 64]
            m = 64
        else:
            old = current
            if mode in ("A", "B"):
                current = int(mode == "B")
            elif old is None or mode == "renew":
                current = int(fires(fit["start"], x))
            elif mode != "hold":
                if mode == "restart":
                    current = int(fires(fit["start"], x))
                slots = [x[3:9], x[9:]]
                obs = [age, current, x[1]] + slots[current] + slots[1 - current]
                if (mode != "visible" or a[0] != a[1]) and fires(fit["model"], obs):
                    current ^= 1
            if old is not None:
                counts[0] += 1
                if current != old:
                    counts[1] += 1
                    counts[2] += a[0] != a[1]
                    age = 0
            age += 1
            m = a[current]
            choices[" ".join(map(square, p[len(path) :]))] = ("AB"[current], square(m))
        stream.append(m)
        return visit(p + bytes([m]), step(b, turn, m), current, age)

    win = visit(path, board(path))
    assert data["proofs"][mode + str(h)][index] == [
        int(win),
        bytes(stream).hex(),
        counts,
    ]
    line, black, white = leaves[-1]
    return (
        win,
        choices,
        (" ".join(map(square, line)), black, white) if not win else None,
    )


if __name__ == "__main__":
    for h in (0, 1):
        for mode in ("learn", "visible"):
            w, c, loss = examine(h=h, mode=mode)
            print(h, mode, w, loss, list(c.items())[:4])
    if "--all" in sys.argv:
        for j in range(2):
            for k in evidence(j)[0]["proofs"]:
                for i in range(512):
                    examine(j, i, int(k[-1]), k[:-1])
            print("Reconstructed panel", j)
