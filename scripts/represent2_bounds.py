"""Offline decomposition after the Direct results have been frozen."""

import csv
import subprocess
import numpy as np

from represent2_depth import root, lab
from represent2_scores import table
from represent_models import check
from privileged_data import save
from represent2_report import ci

depth = 10


def main():
    check(root / "adjudication.sha256")
    outcomes = {}
    for p in sorted((lab / "audit").glob("*.txt"), key=lambda x: int(x.stem)):
        outcomes.update([r.split() for r in p.read_text().splitlines()])
    assert len(outcomes) == 23577
    folder = lab / "bounds"
    folder.mkdir(exist_ok=True)
    paths = list(outcomes)
    analysis = []
    for j in range(0, len(paths), 256):
        subset = paths[j : j + 256]
        file = folder / f"{j}.txt"
        if not file.exists():
            z = subprocess.check_output(
                ["target/release/examples/relations_audit"],
                input="\n".join(subset) + "\n",
                text=True,
            )
            save(file, z)
        analysis.append(file.read_text())
        if j % 2048 == 0:
            print(j, flush=True)
    archive = "".join(analysis)
    lookup = {}
    nodes = 0
    for line, s in zip(archive.splitlines(), paths, strict=True):
        actual, n, *v = line.split()
        assert actual == s and len(v) == 7
        lookup[s] = list(map(int, v))
        nodes += int(n)
    games = next(
        r.split()[8:]
        for r in (root / "games-arena.txt").read_text().splitlines()
        if r.split()[2] == "primary"
    )
    turns = list(csv.DictReader((root / "turns.csv").open()))
    states = [games[int(r["game"])][: int(r["ply"])] for r in turns]
    act = np.array([int(games[int(r["game"])][int(r["ply"])]) for r in turns])
    score = np.array([lookup[s] for s in states])
    y = np.array([["XLDW".index(c) - 2 for c in outcomes[s]] for s in states])
    assert np.array_equal(score == -99, y == -2)
    index = np.arange(len(y))
    regret = y.max(1) - y[index, act]
    assert np.array_equal(regret, [int(r["paid"]) for r in turns])
    age = np.array([len(s) for s in states])
    student = np.array([int(r["student"]) for r in turns], bool)
    ids = np.array([int(r["game"]) // 2 for r in turns])
    rows = []
    scores = []
    before = np.zeros_like(y, dtype=bool)
    for d in range(1, depth + 1):
        solved = (age[:, None] + d >= 42) | ((score != 0) & (d + abs(score) > depth))
        assert not np.any(before & ~solved)
        before = solved
        fixed = np.where(score == -99, -2, np.sign(score))
        low = np.where(solved, fixed, -1)
        high = np.where(solved, fixed, 1)
        assert ((low <= y) & (y <= high)).all()
        dominated = high[index, act] < low.max(1)
        exposed = (high[index, act] == -1) & (high.max(1) > -1)
        assert not (dominated & (regret == 0)).any()
        for label, mask in [
            ("all", age >= 0),
            ("middle", (age >= 12) & (age < 26)),
            ("early", age < 12),
            ("end", age >= 26),
        ]:
            delta = np.bincount(
                ids,
                weights=25 * mask * regret * (1 - 2 * student.astype(int)) * dominated,
                minlength=512,
            )
            scores.append([d, label, *ci(delta)])
            for role, who in [("Zero", student), ("ARENA", ~student)]:
                group = mask & who
                amount = regret[group].sum()
                exact = regret[group & dominated].sum()
                avoid = regret[group & exposed].sum()
                rows.append(
                    [
                        d,
                        label,
                        role,
                        group.sum(),
                        (group & (regret > 0)).sum(),
                        amount / 2,
                        (group & dominated).sum(),
                        exact / 2,
                        100 * exact / amount,
                        (group & exposed).sum(),
                        avoid / 2,
                        100 * avoid / amount,
                        (group & exposed & (regret == 0)).sum(),
                    ]
                )
    table(
        "bounds",
        "depth phase player turns mistakes concessions provable_errors proved_points proved_pct exposed exposed_points exposed_pct exposed_equal_outcome",
        rows,
    )
    table("bounds-net", "depth phase proved_net_pp lo hi", scores)
    save(root / "bounded-returns.txt", archive)
    print("visited", nodes, "states", len(lookup), flush=True)


if __name__ == "__main__":
    main()
