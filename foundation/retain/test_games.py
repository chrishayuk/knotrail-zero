"""Sealed C4 test. Choose all moves before scoring with Pons."""

from alternatives import draw, exclude
from learn_adapter import load, write, res, digest, lab, candidate
from local_view import propose
from evidence import remember, direct
from world import moves, replay
from random import Random
from pathlib import Path
import os
import subprocess


def decisions(fits, p, b):
    src = [direct("c", b, p, i) for i in range(2)]
    legal = moves("c", b)
    rows = [
        propose(
            b,
            src,
            legal,
            fits[f"{h}rank"]["model"],
            fits[f"{h}permit"]["model"],
            candidate,
        )
        for h in range(6)
    ]
    return dict(
        path="".join(str(a + 1) for a in p), source=src, legal=legal, players=rows
    )


def solve(rows):
    src = Path(os.environ.get("PONS_DIR", "../crossover"))
    text = "".join(r["path"] + "\n" for r in rows)
    answers = subprocess.check_output(
        ["./pons", "-w", "-a"], input=text, cwd=src, text=True
    )
    for r, line in zip(rows, answers.splitlines(), strict=True):
        key, *scores = line.split()
        assert key == r["path"] and len(scores) == 7
        values = {
            str(i): (x > 0) - (x < 0)
            for i, x in enumerate(map(int, scores))
            if x != -1000
        }
        assert list(map(int, values)) == list(r["legal"])
        r["wdl"] = values


if __name__ == "__main__":
    fits = load(res / "c-fits.gz")
    assert len(fits) == 12 and load(res / "c-seal.json") == {
        k: digest(v) for k, v in fits.items()
    }
    seen, blocked = exclude()
    for rows in load(res / "c-lessons.gz").values():
        remember("c", seen, rows)
    tests = []
    for j in range(2):
        rng = Random(936201 + j)
        for _ in range(512):
            p, b = draw(rng, seen, blocked, 32)
            tests.append(decisions(fits, p, b))
    p = tuple(int(c) - 1 for c in "41613236767551271442")
    tests.append(decisions(fits, p, replay("c", p)))
    write(lab / "c-pred.gz", tests)
    solve(tests)
    assert tests[-1]["source"] == [1, 2] and [
        m for m, v in tests[-1]["wdl"].items() if v == 1
    ] == ["3"]
    write(res / "c-test.gz", tests)
    print("Pons WDL", len(tests), "including historical regression")
