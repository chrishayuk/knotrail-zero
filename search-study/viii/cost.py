"""Measured CPU components. Do not double count subprocess timing included in totals."""

from forks import read, dest, prev
import itertools


def report():
    forks = read(dest / "fork-cpu.gz")
    for label in ("original", "restore", "cuts"):
        calls = [
            r
            for h in forks
            for k, v in h.items()
            if (k.isdecimal() if label == "cuts" else k == label)
            for r in v
        ]
        print(
            label,
            "native CPU",
            sum(r[1] for r in calls),
            "max RSS",
            max(r[2] for r in calls),
            "max db",
            max(r[4] for r in calls),
        )
    original_cost = read(prev / "r-cpu.gz")
    print("VII future fit only", sum(r[1] for h in original_cost for r in h["future"]))
    s = read(prev / "screen-cost.json")
    print("VII shared screen", s["practice"] + sum(s["applied"]))
    for file in [dest / "develop-cpu.gz", dest / "exchange/cpu.gz"]:
        data = list(itertools.chain.from_iterable(read(file)))
        histories = [
            read(
                file.parent
                / (("develop-" if file.parent == dest else "course-") + str(h) + ".gz")
            )
            for h in range(12)
        ]
        fits = [f for h in histories for lesson in h for f in lesson["fits"].values()]
        print(
            file.name,
            len(fits),
            "all CPU",
            sum(c["total"] for c in data),
            "collect CPU",
            sum(c["teacher"] for c in data),
            "double scores",
            sum(f["actions"] * 2 for f in fits),
            "UCT teaching sims",
            len(data) * 12 * 2 * 10 * 64,
        )
    data = read(dest / "exam-cpu.json")
    print(
        "assessment",
        sum(r[k][0] for r in data for k in r),
        "UCT calls",
        sum(r["play"][2] for r in data),
    )
    print(
        "replication assessment",
        sum(t[0] for r in read(dest / "exchange/exam-cpu.json") for t in r),
    )
    print("record bytes", sum(f.stat().st_size for f in dest.rglob("*") if f.is_file()))


if __name__ == "__main__":
    report()
