"""Check archived playing scores, timing, original errors and subsequent corrections."""

from pathlib import Path
from collections import Counter
from statistics import mean, stdev
from math import sqrt
import sys

if not __debug__:
    raise RuntimeError("Run without -O")
root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/championship")


def rows(name):
    return [r.split() for r in (root / f"{name}.txt").read_text().splitlines()[1:]]


def board(line):
    b = [""] * 7
    for i, c in enumerate(line):
        b[int(c) - 1] += "AB"[i % 2]
    return tuple(min(b, b[::-1]))


xs = rows("openings")
assert len(xs) == len({board(x) for (x,) in xs}) == 384
games = 0
for stage, expected in [("ten", 3), ("scaling", 4), ("replicas", 18), ("clock", 9)]:
    block = rows(stage)
    assert len(block) == len({(r[0], r[2]) for r in block}) == expected
    series = []
    for key, track, vs, w, d, lost, a, b, t, u, pairs in block:
        assert len(pairs) == (2401 if stage == "ten" else 384)
        outcomes = [divmod(int(k), 3) for k in pairs]
        assert Counter(z for o in outcomes for z in o) == Counter(
            {2: int(w), 1: int(d), 0: int(lost)}
        )
        scores = [25 * (i + j) for i, j in outcomes]
        series.append(scores)
        games += 2 * len(scores)
        print(
            f"{stage} {key} {vs} {mean(scores):.2f} ± {1.96 * stdev(scores) / sqrt(len(scores)):.2f}%, {float(t) / int(a):.1f} vs {float(u) / int(b):.1f} us"
        )
    if stage == "ten":
        z = list(map(mean, zip(*series)))
        print(f"Across streams {mean(z):.3f} ± {1.96 * stdev(z) / sqrt(len(z)):.2f}")
print(f"Verified {games} games")
original = Path("results/tournament")
exam = (original / "endgames.txt").read_text().splitlines()[1:]
before = next(
    s.split()[-1]
    for s in (original / "accuracy.txt").read_text().splitlines()
    if s.startswith("joint-mirror ")
)
accuracy = rows("accuracy")
assert len(accuracy) == len(exam) == 192
wrong = [set() for _ in range(4)]
for i, (r, case) in enumerate(zip(accuracy, exam), 1):
    assert int(r[0]) == i and r[1] == case.split()[2] and r[2] == before[i - 1]
    for ids, c in zip(wrong, r[2:]):
        if not int(r[1]) & (1 << (int(c) - 1)):
            ids.add(i)
assert wrong[0] == {int(r[0]) for r in rows("misses")} and len(wrong[0]) == 5
for r in rows("misses"):
    i = int(r[0])
    a = accuracy[i - 1]
    assert r[1] == exam[i - 1].split()[0] and r[5] == a[2] and r[8:11] == a[3:]
    options = [v for v in rows("options") if v[0] == r[0]]
    assert r[2] == "".join(v[1] for v in options if v[2] == exam[i - 1].split()[1])
    assert sum(int(v[5]) for v in options) == 99
    assert abs(sum(float(v[3]) for v in options) - 1) < 1.0e-6
    assert max(options, key=lambda v: (int(v[5]), float(v[6])))[1] == r[5]
print("Incorrect first moves by budget", *[sorted(ids) for ids in wrong])
