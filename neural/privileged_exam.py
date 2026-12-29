"""Examination only. Allow just the frozen diagnostic files and original Direct."""

from pathlib import Path
from hashlib import sha256
from io import StringIO

from crossover import challenge, cases
from direct_exam import Direct, record
from structure_exam import FixedArena

root = Path("results/privileged")
lab = Path("work/privileged")


def main():
    players = []
    for row in (root / "diagnostics.sha256").read_text().splitlines():
        h, p = row.split()
        path = Path(p)
        assert sha256(path.read_bytes()).hexdigest() == h
        if path.suffix in {".model", ".diagnostic"}:
            assert path == Path("results/championship/direct.model") or (
                path.parent == lab and path.suffix == ".diagnostic"
            )
            players.append(path)
    assert len(players) == 12
    starts = (root / "openings.txt").read_text().splitlines()
    assert len(starts) == 1024
    games = StringIO()
    arena = FixedArena()
    for path in players:
        challenge(arena, Direct(path), starts, games)
    record(root / "matches.txt", games.getvalue())
    print("Distinct ARENA decisions", len(arena.played), flush=True)
    inputs = [
        s.split()[0]
        for name in ("fit", "holdout")
        for s in (lab / (name + ".txt")).read_text().splitlines()
    ]
    inputs.extend(r["moves"] for r in cases())
    actions = []
    for path in players:
        agent = Direct(path)
        a = agent.choices(inputs, range(len(inputs)))
        agent.close()
        actions.append(path.stem + " " + "".join(map(str, a)) + "\n")
    record(root / "decisions.txt", "".join(actions))


if __name__ == "__main__":
    main()
