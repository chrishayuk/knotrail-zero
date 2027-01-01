"""Run independent CPU matches from the repository root, then referee them."""

import csv
import multiprocessing as mp
from pathlib import Path
import random
import runpy
from statistics import mean, median
import subprocess
import sys

sys.path.insert(0, "neural")
import cup

data = Path("search-study/data")
scratch = Path("work/search-aligned")
starts = (data / "openings.txt").read_text().splitlines()
assert len(starts) == 128
arms = (2, 3, 4)
times = (25, 100)


def init():
    import clocks
    from external import ArenaNet

    cup.clocks = clocks
    cup.net = ArenaNet()
    cup.meters = {}
    for arm in arms:
        cup.meter = subprocess.Popen(
            ["search-study/target/release/search-study", str(arm)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        cup.meters[arm] = cup.meter
        cup.guided(starts[0], 2000)


def pair(task):
    arm, ms, k = task
    cup.meter = cup.meters[arm]
    return task, cup.pair((ms, k, starts[k]))[2]


def path(task):
    return scratch / ("%s-%s-%s.pair" % task)


def run():
    tasks = [(a, t, k) for k in range(len(starts)) for t in times for a in arms]
    random.Random(32012).shuffle(tasks)
    with mp.get_context("spawn").Pool(5, initializer=init) as pool:
        for task, text in pool.imap_unordered(
            pair, [u for u in tasks if not path(u).exists()]
        ):
            partial = path(task).with_suffix(".tmp")
            partial.write_text(text)
            partial.replace(path(task))
    for t in times:
        for a in arms:
            (data / f"games-{a}-{t}.txt").write_text(
                "".join(path((a, t, k)).read_text() for k in range(len(starts)))
            )


def audit(folder):
    referee = runpy.run_path("scripts/cup-audit.py")
    with (folder / "scores.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "ms arm wins draws losses score low high delta low_delta high_delta zero_us arena_us zero_median arena_median".split()
        )
        for t in times:
            for a in arms:
                text = (folder / f"games-{a}-{t}.txt").read_text()
                p, sims, cost = referee["clock"](text, t, starts)
                assert len(p) == 2 * len(starts)
                scores = referee["score"](p)
                if a == 2:
                    base = scores
                delta = [s - b for s, b in zip(scores, base, strict=True)]
                w.writerow(
                    [
                        t,
                        a,
                        *(p.count(i) for i in [2, 1, 0]),
                        *referee["interval"](scores),
                        *referee["interval"](delta),
                        *(round(mean(c), 2) for c in reversed(cost)),
                        *map(median, reversed(sims)),
                    ]
                )


if __name__ == "__main__":
    if "audit" not in sys.argv:
        run()
    audit(data / "initial")
    audit(data)
