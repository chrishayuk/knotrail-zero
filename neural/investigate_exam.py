"""Search-free assessment of hash-locked players only."""

from pathlib import Path
from hashlib import sha256
from io import StringIO
from crossover import challenge, cases
from direct_exam import Direct, record
from structure_exam import FixedArena

root = Path("results/investigate")


def main():
    paths = []
    for row in (root / "students.sha256").read_text().splitlines():
        h, p = row.split()
        file = Path(p)
        assert sha256(file.read_bytes()).hexdigest() == h
        if p.endswith(".model"):
            paths.append(file)
    assert len(paths) == 145
    arena = FixedArena()
    starts = (root / "openings.txt").read_text().splitlines()
    assert len(starts) == 512
    inputs = [row["moves"] for row in cases()]
    inputs.extend(
        s
        for r in Path("results/structure/theory.txt").read_text().splitlines()
        for s in r.split()[1:3]
    )
    decisions = []
    matches = StringIO()
    for p in paths:
        agent = Direct(p)
        pred = agent.choices(inputs, range(len(inputs)))
        decisions.append(p.stem + " " + "".join(map(str, pred)) + "\n")
        agent.close()
        if p.stem == "direct" or p.stem.endswith("-4"):
            challenge(arena, Direct(p), starts, matches)
    record(root / "matches.txt", matches.getvalue())
    record(root / "decisions.txt", "".join(decisions))


if __name__ == "__main__":
    main()
