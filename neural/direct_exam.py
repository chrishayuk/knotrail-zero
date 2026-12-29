"""Independent evaluation only. Freeze selection before invoking this file."""

from pathlib import Path
from hashlib import sha256
import subprocess
import sys
import io
from crossover import Player, challenge, cases

root = Path("results/zero-iii")
lab = Path("work/zero-iii")
base = Path("results/championship/direct.model")


class Direct(Player):
    def __init__(self, model):
        self.name = model.stem
        self.n = self.micros = self.calls = 0
        self.cpu = 0.0
        self.proc = subprocess.Popen(
            ["target/release/examples/challenge", str(model), "0", "0"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )


def record(p, data):
    if p.exists():
        assert p.read_text() == data, p
    else:
        p.write_text(data)


def students():
    players = [base]
    for line in (root / "students.sha256").read_text().splitlines():
        h, name = line.split()
        assert sha256((root / name).read_bytes()).hexdigest() == h
        players.append(root / name)
    assert len(players) == 4
    return players


def matches():
    starts = (root / "openings.txt").read_text().splitlines()
    assert len(starts) == 512
    arena = Player("ARENA")
    for p in students():
        dst = root / f"match-{p.stem}.txt"
        out = io.StringIO()
        challenge(arena, Direct(p), starts, out)
        record(dst, out.getvalue())


def panels():
    primary = students()
    boards = [row["moves"] for row in cases()]
    boards += [s.split()[0] for s in (root / "referee.txt").read_text().splitlines()]
    rows = []
    models = [base]
    for row in (root / "dev.txt").read_text().splitlines():
        seed, arm, *_ = row.split()
        if arm == "parent":
            continue
        model = lab / f"{arm}-{seed}.model"
        if root / model.name in primary:
            assert (root / model.name).read_bytes() == model.read_bytes()
        models.append(model)
    for path in models:
        zero = Direct(path)
        moves = zero.choices(boards, range(len(boards)))
        zero.close()
        rows.append(path.stem + " " + "".join(map(str, moves)) + "\n")
    record(root / "panel.txt", "".join(rows))


if __name__ == "__main__":
    {"panels": panels, "matches": matches}[sys.argv[1]]()
