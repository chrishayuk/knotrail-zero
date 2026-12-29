"""End-to-end CPU at a fixed simulation count on the clock panel's initial moves."""

import csv
import resource
import subprocess
from pathlib import Path

data = Path("search-study/data")
openings = (data / "openings.txt").read_text()


def cpu():
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return c.ru_utime + c.ru_stime


with (data / "cost.csv").open("w") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["arm", "boards", "simulations", "mean_us", "changed_vs_root"])
    for arm in (2, 1, 3, 4, 7, 5, 6):
        start = cpu()
        lines = subprocess.check_output(
            ["search-study/target/release/search-study", str(arm)],
            input=openings,
            text=True,
        ).splitlines()
        elapsed = cpu() - start
        assert len(lines) == len(openings.splitlines()) == 128
        moves = "".join(r[-1] for r in lines)
        if arm == 2:
            root = moves
        writer.writerow(
            [
                arm,
                len(lines),
                1000,
                round(1e6 * elapsed / len(lines), 2),
                sum(a != b for a, b in zip(moves, root, strict=True)),
            ]
        )
        out.flush()
