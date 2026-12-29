"""Replay both players on the same actual match positions. Solver is used offline only."""

import subprocess
from crossover import OUT, LAB, Player


def games():
    rows = (OUT / "reference-games.txt").read_text().splitlines()
    (row,) = [r.split() for r in rows if r.startswith("ARENA 0 guided 100 ")]
    return row[8:]


def solve():
    boards = list(
        dict.fromkeys(line[:i] for line in games() for i in range(6, len(line)))
    )
    one_based = ["".join(str(int(c) + 1) for c in line) for line in boards]
    out = subprocess.run(
        ["./pons", "-w", "-a"],
        cwd=LAB,
        input="\n".join(one_based) + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    assert [s.split()[0] for s in out.stdout.splitlines()] == one_based
    (LAB / "played.txt").write_text(out.stdout)


def labels():
    def sign(x):
        return "X" if x == -1000 else "LDW"[1 + int(x > 0) - int(x < 0)]

    boards = {}
    for row in (LAB / "played.txt").read_text().splitlines():
        s, *scores = row.split()
        boards["".join(str(int(c) - 1) for c in s)] = "".join(
            sign(int(c)) for c in scores
        )
    assert list(boards) == list(
        dict.fromkeys(line[:i] for line in games() for i in range(6, len(line)))
    )
    return boards


if __name__ == "__main__":
    import sys

    if "--solve" in sys.argv:
        solve()
    boards = labels()
    lines = list(boards)
    with (OUT / "played.txt").open("w") as f:
        print("moves scores guided direct arena", file=f)
        choices = []
        for name, n in [("guided", 100), ("direct", 0), ("ARENA", 0)]:
            a = Player(name, n)
            choices.append(a.choices(lines, range(len(lines))))
            a.close()
        for line, moves in zip(lines, zip(*choices, strict=True), strict=True):
            print(line, boards[line], *moves, file=f)
