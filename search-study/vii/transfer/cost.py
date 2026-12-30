"""Recorded native CPU seconds and disk bytes, excluding the original VI work."""

from fit import dest, read, schedules
from promote import methods
from statistics import mean


def count(p):
    fit = read(dest / f"{p}-cpu.gz")
    usage = read(dest / p / "usage.json")
    assert len(fit) == len(usage)
    print(p, "histories", len(fit), "assembly", sum(x["assembly"] for x in fit))
    groups = {}
    for name in schedules if p == "w" else methods:
        totals = [sum(row[1] for row in x[name]) for x in fit]
        peak = max(row[2] for x in fit for row in x[name])
        size = mean(x[name][-1][-1] for x in fit)
        groups[name] = sum(totals)
        print(name, round(mean(totals), 4), peak, size)
    print("fit", sum(groups.values()), "parity", sum(u["parity"][1] for u in usage))
    print(
        "scores CPU",
        sum(u["parity"][2] for u in usage),
        "proof CPU",
        sum(u["proof"][0] for u in usage),
        "games CPU",
        sum(u["games"][0] for u in usage),
        "UCT calls",
        sum(u["games"][2] for u in usage),
    )
    if p == "r":
        screen = read(dest / "screen-cost.json")
        print("practice", screen["practice"], "target", sum(screen["applied"]))


if __name__ == "__main__":
    count("w")
    count("r")
