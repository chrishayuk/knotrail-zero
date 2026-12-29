"""Post-fit measurement. The exact solver never provides a target for the fit."""

import sys
from crossover import OUT, LAB, Player, panel, challenge, exam
from shutil import copyfile


def test(seed):
    copyfile(LAB / f"teacher-{seed}.txt", OUT / f"source-{seed}.txt")
    roots = [
        s.replace("-", "")
        for source, s, *_ in (
            r.split() for r in (OUT / "opening.txt").read_text().splitlines()
        )
        if source == "new"
    ]
    starts = panel()
    ext = Player("ARENA")
    with (
        (OUT / f"fit-{seed}.txt").open("w") as games,
        (OUT / f"exam-{seed}.txt").open("w") as solved,
        (OUT / f"early-{seed}.txt").open("w") as early,
    ):
        for arm in ("targeted", "shallow", "uniform"):
            for n in (0, 100):
                a = Player(f"{arm}-{seed}", n)
                choices = a.choices(roots, range(len(roots)))
                print(a.name, n, "".join(map(str, choices)), file=early, flush=True)
                exam(a, solved)
                challenge(ext, a, starts, games)


if __name__ == "__main__":
    test(int(sys.argv[1]))
