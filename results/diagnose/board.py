"""Boards, the records, and Pascal Pons' solver. Used by the other programs here."""
import csv, gzip, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB, WORK = Path("work/crossover"), Path("work/diagnose")
RECORDS = ("official", "field")


def columns(line):
    """A position: what stands in each column from below, 0 for the first player."""
    cols = [""] * 7
    for i, c in enumerate(line):
        cols[int(c)] += "01"[i % 2]
    return cols


def key(line):
    """One name for a position and its mirror image, and whether it was turned."""
    a = columns(line)
    b = a[::-1]
    return (".".join(b), True) if b < a else (".".join(a), False)


def turn(line):
    return "".join(str(6 - int(c)) for c in line)


def games():
    """Every game: record, the two players by seat, opening, moves."""
    for record in RECORDS:
        with gzip.open(f"results/general/{record}/games.csv.gz", "rt") as f:
            for r in csv.DictReader(f):
                seat = int(r["zero_seat" if record == "official" else "player_seat"])
                # The official player is the one that is called zero in the championship.
                names = [{"player": "zero", "arena": "network", "arena-checked": "network-checked"}.get(n, n)
                         for n in (r["player"], r["opponent"])]
                yield record, (names if seat == 0 else names[::-1]), r["opening"], r["moves"]


def solve(lines, exact=False, threads=12, size=256):
    """The solver's score of every column, for the player to move. None if it is full.
    Without `exact` only the sign means anything."""
    lines = list(lines)

    def chunk(part):
        ask = ["".join(str(int(c) + 1) for c in s) for s in part]
        out = subprocess.run(["./pons", "-a"] + ([] if exact else ["-w"]), cwd=LAB, text=True,
                             input="\n".join(ask) + "\n", capture_output=True, check=True).stdout
        rows = [r.split() for r in out.splitlines()]
        assert [r[0] for r in rows] == ask and all(len(r) == 8 for r in rows)
        return [[None if x == "-1000" else int(x) for x in r[1:]] for r in rows]

    # Neighbours share what the solver has found out, so the lines are sorted.
    order = sorted(range(len(lines)), key=lambda i: lines[i])
    parts = [order[i : i + size] for i in range(0, len(order), size)]
    out = [None] * len(lines)
    with ThreadPoolExecutor(threads) as pool:
        for part, got in zip(parts, pool.map(lambda p: chunk([lines[i] for i in p]), parts)):
            for i, r in zip(part, got):
                out[i] = r
    return out


def sign(x):
    return None if x is None else (x > 0) - (x < 0)


def winner(line):
    """The seat that the last stone won for, None if it won nothing."""
    cells, height = {}, [0] * 7
    for i, c in enumerate(map(int, line)):
        cells[c, height[c]] = i % 2
        height[c] += 1
    x, who = int(line[-1]), (len(line) - 1) % 2
    y = height[x] - 1
    for dx, dy in (1, 0), (0, 1), (1, 1), (1, -1):
        n = 1
        for s in 1, -1:
            k = 1
            while cells.get((x + s * k * dx, y + s * k * dy)) == who:
                n, k = n + 1, k + 1
        if n >= 4:
            return who
