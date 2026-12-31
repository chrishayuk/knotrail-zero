"""Frozen selectors on new middlegames, exclusively for independent assessment."""

from test_games import decisions, solve
from alternatives import exclude, draw
from learn_adapter import check_load, digest, load, write, lab, res
from evidence import remember
from world import moves, play, result
from random import Random


def main():
    fits = load(res / "c-fits.gz")
    assert len(fits) == 12 and load(res / "c-seal.json") == {
        k: digest(v) for k, v in fits.items()
    }
    seen, blocked = exclude()
    for rows in load(res / "c-lessons.gz").values():
        remember("c", seen, rows)
    rows = []
    for j in range(2):
        rng = Random(936311 + j)
        while len(rows) < 512 * (j + 1):
            p, b = draw(rng, seen, blocked, 20)
            if any(
                result(play(side, a)) is not None
                for side in (b, b[::-1])
                for a in moves("c", b)
            ):
                continue
            rows.append(decisions(fits, p, b))
    write(lab / "middle-pred.gz", rows)
    outputs = []
    for j in range(0, len(rows), 64):
        check_load()
        f = lab / f"middle-{j}.gz"
        batch = rows[j : j + 64]
        if not f.exists():
            solve(batch)
            write(f, batch)
        answers = load(f)
        assert digest([dict(r, wdl=None) for r in answers]) == digest(
            [dict(r, wdl=None) for r in batch]
        )
        outputs.extend(answers)
        print(len(outputs))
    write(res / "middle.gz", outputs)


if __name__ == "__main__":
    main()
