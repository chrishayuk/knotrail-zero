"""Second panel. Each independent unit includes a fit and its own paired openings."""

from statistics import mean, stdev
from measure import pred, check, interval
from data import put, read, freeze
from follow import dst, targets, path
import csv
import io
import math


def payoff(score):
    def norm(d):
        return 1 + (d > 0) - (d < 0)

    assert len(score) == 256
    return [(norm(x) + norm(y)) / 4 for x, y in zip(score[::2], score[1::2])]


def cpu(c, i):
    return c["assembly"] + sum(r[0] for r in c["init"] + c["cycle"][:i])


def trajectory(k, arm, c, mass, exact, pairs):
    name = arm + ".0"
    previous = set()
    ever = set()
    blocks = 0
    offered = 0
    for i, r in enumerate(read(path(k, arm))):
        name = f"{arm}.{i}"
        accuracy, win, choice = exact[name]
        current = {j for j, y in enumerate(win) if y}
        if i == 0:
            before = previous = ever = current
        new = current - ever
        back = (current - previous) & ever
        lost = previous - current
        blocks += int(i > 0 and r["selected"] != 99)
        offered += r.get("n", 0)
        assert len(current) == len(previous) + len(new) + len(back) - len(lost)
        yield dict(
            k=k,
            budget=1024 if k < 18 else 512,
            arm=arm,
            cycle=i,
            accepts=blocks,
            selected=r.get("selected", ""),
            terms=len(r["terms"]),
            candidates=offered,
            scans=8 * offered,
            observations=c["examples"],
            private=c["private"],
            cpu=round(cpu(c, i), 6),
            database=c["cycle"][i - 1][3] if i else c["start"],
            peak=max(z[1] for z in c["init"] + c["cycle"][:i]),
            pin=r["pin"],
            private_CE=r["loss"] / 1e12,
            private_mass=r["share"] / 1e12,
            sealed_CE=mean(mass[name][1]),
            sealed_mass=mean(mass[name][0]),
            accuracy=mean(accuracy),
            guarantees=len(current),
            retained=len(before & current),
            missing=len(before - current),
            loss=len(lost),
            recovery=len(back),
            first=len(new),
            net=len(current) - len(previous),
            uct=mean(pairs[name]) if name in pairs else "",
        )
        previous = current
        ever = ever | current


def compare(u, v):
    delta = [
        [100 * (x - y) for x, y in zip(a, b, strict=True)]
        for a, b in zip(u, v, strict=True)
    ]
    means = list(map(mean, delta))
    width = 1.96 * math.sqrt(sum(stdev(c) ** 2 / len(c) for c in delta)) / len(delta)
    return dict(
        learner_panel=interval(means),
        positive=sum(x > 0 for x in means),
        start_halfwidth=width,
        pairings=[interval(means[i::3]) for i in range(3)],
        individual=means,
    )


def analyse():
    costs = read(dst / "costs.json.gz")
    games = read(dst / "margins.json.gz")
    rows = []
    by = []
    for k in range(36):
        mass = pred(k, True)
        exact = check(k, True)
        pairs = {m: payoff(score) for m, score in games[str(k)].items()}
        assert len(pairs) == 19
        assert all(
            exact[x + ".0"] == exact["A.0"] and mass[x + ".0"] == mass["A.0"]
            for x in targets
            if x not in ("B", "C")
        )
        for m in targets:
            rows.extend(trajectory(k, m, costs[path(k, m).name], mass, exact, pairs))
        by.append(pairs)
    f = io.StringIO()
    wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
    freeze(dst / "trajectory.csv", f.getvalue())
    comp = {}
    for a, b in [("P.2", m + ".2") for m in targets if m != "P"] + [
        ("P.2", "S.1"),
        ("P.10", "A.10"),
        ("P.2", "A.0"),
        ("P.10", "A.0"),
        ("C.2", "B.2"),
        ("K.2", "A.2"),
        ("K.2", "Freq.2"),
        ("K.2", "R3.2"),
        ("K1.2", "A.2"),
        ("K.2", "K1.2"),
        ("A.2", "A.0"),
        ("B.0", "A.0"),
    ]:
        value = [
            compare((d[a] for d in cohort), (d[b] for d in cohort))
            for cohort in [by[:18], by[18:], by]
        ]
        comp[a + "-" + b] = value
        print(
            a,
            b,
            *[[round(n, 3) for n in r["learner_panel"]] for r in value],
            value[-1]["positive"],
        )
    put(dst / "comparisons.json.gz", comp)


if __name__ == "__main__":
    analyse()
