"""Post-freeze only. Match each student against the same external direct opponent."""

from pathlib import Path
from hashlib import sha256
import io
import sys
from crossover import Player, challenge, cases
from direct_exam import Direct, record

root = Path("results/structure")


def students():
    result = []
    for line in (root / "students.sha256").read_text().splitlines():
        h, s = line.split()
        file = Path(s)
        assert sha256(file.read_bytes()).hexdigest() == h
        if s.endswith(".model"):
            result.append(file)
    assert len(result) == 16
    return result


class FixedArena(Player):
    def __init__(self):
        super().__init__("ARENA")
        self.played = {}

    def choices(self, lines, ids):
        fresh = list(dict.fromkeys(s for s in lines if s not in self.played))
        moves = super().choices(fresh, range(len(fresh)))
        self.played.update(zip(fresh, moves, strict=True))
        return [self.played[s] for s in lines]


def games():
    models = students()
    arena = FixedArena()
    starts = (root / "championship.txt").read_text().splitlines()
    assert len(starts) == 512
    for m in models:
        out = io.StringIO()
        challenge(arena, Direct(m), starts, out)
        record(root / f"games-{m.stem}.txt", out.getvalue())
    print("ARENA direct prefixes", len(arena.played))


def assessment():
    models = students()
    lines = [r["moves"] for r in cases()]
    for name in ["family", "conflict"]:
        lines.extend(
            s.split()[0] for s in (root / f"{name}-labels.txt").read_text().splitlines()
        )
    output = []
    for m in models:
        agent = Direct(m)
        actions = agent.choices(lines, range(len(lines)))
        agent.close()
        output.append(m.stem + " " + "".join(map(str, actions)) + "\n")
    record(root / "panel.txt", "".join(output))


if __name__ == "__main__":
    {"matches": games, "panels": assessment}[sys.argv[1]]()
