"""Summarise identity-preserving trajectories, censored crossing and early/late contrasts."""

import csv
from measure import out, interval
from data import put
from statistics import mean
from collections import defaultdict


def read_rows(f):
    panel = defaultdict(list)
    with f.open() as s:
        for r in csv.DictReader(s):
            panel[(int(r["k"]), r["arm"])].append(
                {k: float(v) for k, v in r.items() if k not in ("pin", "arm") and v}
            )
    return panel


def consecutive(v):
    a = best = 0
    for x in v:
        a = a + 1 if x else 0
        best = max(best, a)
    return best


def summary(fresh):
    root = out / "confirm" if fresh else out
    d = read_rows(root / "trajectory.csv")
    n = 36 if fresh else 12
    result = {}
    for arm in sorted({m for k, m in d}):
        allruns = [d[(k, arm)] for k in range(n)]
        end = len(allruns[0]) - 1
        fields = [
            "accepts",
            "terms",
            "cpu",
            "accuracy",
            "guarantees",
            "retained",
            "missing",
            "private_mass",
            "sealed_mass",
            "private_CE",
            "sealed_CE",
        ]
        by = []
        for k, run in enumerate(allruns):
            r = run[-1]
            before = run[0]
            by.append(
                dict(
                    held=r["retained"] / before["guarantees"],
                    net=r["guarantees"] - before["guarantees"],
                    new_still_held=r["guarantees"] - r["retained"],
                    first=sum(s["first"] for s in run),
                    recovered=sum(s["recovery"] for s in run),
                    loss_events=sum(s["loss"] for s in run),
                    useful=sum(s["net"] > 0 for s in run),
                    lossless=sum(s["net"] > 0 and s["loss"] == 0 for s in run),
                    streak=consecutive([s["net"] > 0 for s in run]),
                    no_loss_streak=consecutive(
                        [s["net"] > 0 and not s["loss"] for s in run]
                    ),
                    retained95=int(r["retained"] >= 0.95 * before["guarantees"]),
                )
            )
        means = []
        for i in range(end + 1):
            step = [run[i] for run in allruns]
            means.append(
                {
                    v: round(mean(s[v] for s in step), 7)
                    for v in fields + (["uct"] if "uct" in step[0] else [])
                }
            )
        result[arm] = dict(
            steps=means,
            across={k: interval([s[k] for s in by]) for k in by[0]},
            per_fit=by,
        )
        if not fresh:
            crossed = []
            for k, r in enumerate(allruns):
                goal = d[k, "S"][2]["sealed_mass"]
                crossed.append(
                    next(
                        [int(s["cycle"]), int(s["offers"])]
                        for s in r
                        if s["sealed_mass"] >= goal
                    )
                    if any(s["sealed_mass"] >= goal for s in r)
                    else None
                )
            result[arm]["crossing"] = crossed
        if arm in (
            ["A", "P"] if fresh else ["A", "B", "P", "C", "D", "S", "safe", "optim"]
        ):
            print(
                arm,
                *[
                    round(result[arm]["across"][v][0], 4)
                    for v in (
                        "held",
                        "net",
                        "new_still_held",
                        "first",
                        "recovered",
                        "loss_events",
                        "useful",
                        "lossless",
                    )
                ],
                max(r["streak"] for r in by),
                sum(r["retained95"] for r in by),
                "crossing" if not fresh else "",
                sum(s is not None for s in crossed) if not fresh else "",
            )
    put(root / "trends.json.gz", result)


if __name__ == "__main__":
    summary(False)
    if (out / "confirm/trajectory.csv").exists():
        summary(True)
