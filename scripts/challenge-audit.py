"""Verify paired game evidence, solved move counts and per-strategy turnover."""

from collections import Counter
from pathlib import Path
import csv
import sys
from statistics import mean, stdev
from math import sqrt

if not __debug__:
    raise ValueError("run without -O")
base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/challenge")
cases = [
    r.split()
    for r in Path("results/tournament/endgames.txt").read_text().splitlines()[1:]
]
curves = []
total = 0
lines = (base / "openings.txt").read_text().splitlines()[1:]
assert len(lines) == 48 and all(
    len(line) == 6 and set(line) <= set("0123456") for line in lines
)


def canonical(line):
    b = [""] * 7
    for i, c in enumerate(line):
        b[int(c)] += "AB"[i % 2]
    return tuple(min(b, b[::-1]))


prior = Path("results/championship/openings.txt").read_text().splitlines()[1:]
old = {canonical("".join(str(int(c) - 1) for c in line)) for line in prior}
new = {canonical(line) for line in lines}
assert len(new) == 48 and not (new & old)


def read(name):
    return [r.split() for r in (base / (name + ".txt")).read_text().splitlines()[1:]]


for name in ["K", "XS", "S", "M"]:
    logs = read(name + "-training")
    assert len(logs) >= 8
    cutoff = max(int(r[0]) for r in logs if float(r[2 if name == "K" else 5]) <= 60)
    print(name, "CPU cap checkpoint", cutoff)
    previous = None
    for g, correct, hard, num, bits, choices in read(name + "-examine"):
        assert (
            len(bits) == 64
            and bits.count("1") == int(num)
            and len(choices) == len(cases)
        )
        scores = []
        for (line, z, mask), c in zip(cases, choices):
            assert c in "1234567" and line.count(c) < 6
            scores.append(int(mask) >> (int(c) - 1) & 1)
        assert sum(scores) == int(correct) == int(hard) + 73
        ids = {i for i, z in enumerate(bits) if z == "1"}
        if previous is not None:
            print(
                "gen",
                g,
                "retained",
                len(ids & previous),
                "lost",
                len(previous - ids),
                "gained",
                len(ids - previous),
            )
        previous = ids
    games = read(name + "-run") + read(name + "-ladder") + read(name + "-search")
    assert len(games) == 24 + (18 if name in ("K", "XS") else 0) + (
        0 if name == "K" else 7
    )
    checks = read(name + "-control")
    assert len(checks) == (1 if name == "K" else 2)
    games += checks
    if name != "K":
        extra = read(name + "-clock")
        assert len(extra) == 1
        games += extra
    seen = set()
    for event, a, b, w, d, lost, cpu, opp, digits in games:
        size, g, n, us = a.split("-")
        assert size == name and float(cpu) > 0 and float(opp) > 0
        assert (event, a, b) not in seen
        seen.add((event, a, b))
        assert set(digits) <= set("012") and len(digits) % 2 == 0
        assert Counter(digits) == Counter({"2": int(w), "1": int(d), "0": int(lost)})
        total += len(digits)
        points = [25 * (int(x) + int(y)) for x, y in zip(digits[::2], digits[1::2])]
        if event in ("curve", "extended"):
            assert len(points) == (48 if n == "0" else 16)
            curves.append(
                [
                    size,
                    int(g) * 32,
                    int(n),
                    int(b.split("-")[2]),
                    int(w),
                    int(d),
                    int(lost),
                    round(mean(points), 3),
                ]
            )
        else:
            assert len(points) == 48
            if event in ("initial", "random"):
                print(event, a, b, round(mean(points), 2))
                continue
            other, other_g, other_n, other_us = b.split("-")
            assert n == other_n and us == other_us
            if event == "compute":
                assert int(g) == cutoff and other == "K"
                assert int(other_g) == max(
                    int(r[0]) for r in read("K-training") if float(r[2]) <= 60
                )
            elif event in ("experience", "time", "clock"):
                assert g == other_g == "8" and other == "K"
            else:
                assert event == "reference" and other in ("direct", "guided")
            print(
                event,
                a,
                b,
                f"K score {100 - mean(points):.2f} ± {1.96 * stdev(points) / sqrt(len(points)):.2f}",
                cpu,
                opp,
            )
with (base / "curves.csv").open("w", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(
        "player games simulations opponent wins draws losses percent".split()
    )
    writer.writerows(sorted(curves))
print("Verified", total, "games")
