"""Audit supplemental same-panel controls and group differences by opening."""

from audit import root, cup, starts
from pathlib import Path


def scores(path, sims, n):
    a, b, c, d, w, draw, losses, p, *lines = path.read_text().split()
    assert (a, int(b), c, int(d)) == ("ARENA", n, "guided" if sims else "direct", sims)
    assert [int(w), int(draw), int(losses)] == [p.count(i) for i in "210"]
    assert len(p) == len(lines) == 2 * len(starts)
    return [cup.check_game(i, line, int(p[i]), starts) for i, line in enumerate(lines)]


def compare():
    out = []
    for sims, n in [(0, 0), (100, 0), (16, 16)]:
        key = f'{"guided" if sims else "direct"}-{sims}-{n}'
        a = scores(root / f"1-{key}.txt", sims, n)
        b = scores(root / (f"3-{key}.txt" if sims else "games-direct.txt"), sims, n)
        diffs = [y - x for x, y in zip(cup.score(a), cup.score(b), strict=True)]
        out.append(
            [
                sims,
                n,
                *cup.summarize("I", a)[2:8],
                *cup.summarize("III", b)[2:8],
                *cup.interval(diffs),
            ]
        )
    cup.save(
        root / "controls.csv",
        "zero_sims arena_sims I_w I_d I_l I_pct I_low I_high III_w III_d III_l III_pct III_low III_high change_pp low high",
        out,
    )
    reference = (root / "arena-actions.txt").read_text().strip()
    assert len(reference) == 6705
    path = Path("work/crossover/pons.json")
    if path.exists():
        from audit import solver

        solver()
        import json

        cases = json.loads(path.read_text())["positions"]
        rows = []

        def check(moves):
            for m, case in zip(moves, cases, strict=True):
                v = case["scores"]
                assert v[int(m)] != -1000
                yield v[int(m)] > 0 if max(v) > 0 else v[int(m)] == 0

        arena = list(check(reference))
        assert sum(arena) == 6026
        for line in (root / "positions.txt").read_text().splitlines():
            name, choices = line.split()
            counts = [0] * 4
            for x, y in zip(check(choices), arena, strict=True):
                counts[2 * int(x) + int(y)] += 1
            rows.append([name, *counts])
        cup.save(
            root / "paired-solver.csv", "id neither arena_only zero_only both", rows
        )


if __name__ == "__main__":
    assert __debug__
    compare()
