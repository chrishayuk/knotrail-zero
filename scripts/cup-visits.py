"""Break down the pilot clocks, never feeding diagnostics into either engine."""

from collections import defaultdict
from pathlib import Path
from statistics import mean, median
import csv
import argparse


def summarize(folder):
    base = Path("results/crossover")
    data = defaultdict(list)
    seen = set()
    for p in sorted([*base.glob("clock-*.txt"), *base.glob("extended-*.txt")]):
        replay = iter((folder / p.name).read_text().splitlines())
        for row in p.read_text().splitlines():
            ms, i, game, _, *turns = row.split()
            ms, i = int(ms), int(i)
            assert (ms, i) not in seen and len(turns) == len(game) - 6
            seen.add((ms, i))
            for j, entry in enumerate(turns):
                n = int(entry.split("/")[0])
                m, k, t, hits, leaves, evals = map(int, next(replay).split())
                assert (ms, i, j) == (m, k, t) and 0 <= leaves <= hits < n
                who = "Zero" if (i + j) % 2 else "ARENA"
                if who == "ARENA":
                    assert evals == n - hits
                else:
                    assert 0 <= evals <= 7 * (n - hits)
                values = (n, hits, leaves, evals)
                data["all", ms, who].append(values)
                if i < 32:
                    data["common", ms, who].append(values)
                    if j == 0:
                        data["identical", ms, who].append(values)
        assert next(replay, None) is None
    assert len(seen) == 800
    out = []
    for (sample, ms, who), values in sorted(data.items()):
        ns, hs, ts, es = zip(*values)
        repeated = [h - t for h, t in zip(hs, ts)]
        expanded = [n - h for n, h in zip(ns, hs)]
        firsts = [n - r for n, r in zip(ns, repeated)]
        out.append(
            [
                sample,
                ms,
                who,
                len(ns),
                sum(ns),
                sum(hs),
                sum(ts),
                sum(es),
                median(ns),
                median(firsts),
                median(expanded),
                round(100 * sum(hs) / sum(ns), 4),
                round(100 * sum(repeated) / sum(ns), 4),
                round(mean(100 * r / n for r, n in zip(repeated, ns)), 4),
                round(mean(expanded), 3),
                round(mean(es), 3),
            ]
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    table = summarize(args.folder)
    with (args.folder / "visits.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "sample ms player turns sims terminal_hits terminal_nodes value_evaluations median_sims median_nodes median_expansions pct_terminal pct_repeat mean_turn_repeat_pct mean_expansions mean_value_evaluations".split()
        )
        w.writerows(table)
    for a, z in zip(table[::2], table[1::2], strict=True):
        assert a[:2] == z[:2] and (a[2], z[2]) == ("ARENA", "Zero")
        print(
            *a[:2],
            "simulation, node, expansion ratios",
            *[round(z[j] / a[j], 2) for j in (8, 9, 10)],
            "repeat % Z / A",
            z[12],
            a[12],
        )
