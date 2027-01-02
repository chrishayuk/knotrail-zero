"""Added after the first results: how often best play ends in zugzwang where Zero was right.
Also every mistake, and not only the first, by how near the end of it is."""
import json, random, sys
from collections import Counter, defaultdict
sys.path.insert(0, "results/diagnose")
from board import *

rng = random.Random(3)
NUM = {"L": -1, "D": 0, "W": 1, "X": None}
values = {k: [NUM[c] for c in v] for k, _, v in (l.split() for l in gzip.open(WORK / "values.gz", "rt"))}
right, wrong = {}, {}
for record, names, opening, line in games():
    if "zero" not in names:
        continue
    seat = names.index("zero")
    for i in range(len(opening), len(line)):
        if i % 2 == seat:
            k, turned = key(line[:i])
            v = values[k][::-1] if turned else values[k]
            legal = [x for x in v if x is not None]
            if len(set(legal)) > 1:
                (right if v[int(line[i])] == max(legal) else wrong).setdefault(k, (line[:i], int(line[i])))
bad = list(wrong.values())
exact = solve([s for s, _ in bad], exact=True)
near = Counter()
for (s, m), v in zip(bad, exact):
    best, n = max(x for x in v if x is not None), len(s)
    a = [22 - best - n // 2] if best > 0 else []
    b = [22 + v[m] - (n + 1) // 2] if v[m] < 0 else []
    near["win at once missed" if a == [1] else "win at once allowed" if b == [1] else "two to four stones" if min(a + b) <= 4 else "further"] += 1
print("all distinct mistakes of Zero:", dict(near))


def ends(starts):
    """Of best play from here: whether the last stone is on the loser's last one."""
    now, done = {s: s for s in starts}, {}
    while now:
        need = sorted(set(now.values()))
        got = dict(zip(need, solve(need, exact=True)))
        later = {}
        for s, l in now.items():
            v = got[l]
            best = max(x for x in v if x is not None)
            l += str(min((c for c in range(7) if v[c] == best), key=lambda c: (abs(c - 3), c)))
            if winner(l) is not None or len(l) == 42:
                done[s] = None if winner(l) is None else l[-1] == l[-2]
            else:
                later[s] = l
        now = later
    return done


# Positions like those in the group: stone 14 or later, decided, and the end far away.
pool = [s for s, _ in right.values() if len(s) >= 13]
rng.shuffle(pool)
pool = pool[:6000]
far = []
for s, v in zip(pool, solve(pool, exact=True)):
    best, n = max(x for x in v if x is not None), len(s)
    if best > 0 and 22 - best - n // 2 > 4:
        far.append(s)
e = ends(far)
by = defaultdict(list)
for s, x in e.items():
    by[(len(s) + 1 - 14) // 4].append(x)
print(f"Zero was right, won and far from the end, stone 14 or later: {sum(map(bool, e.values()))} of {len(e)} end in zugzwang, {100 * sum(map(bool, e.values())) / len(e):.1f}%")
for b, x in sorted(by.items()):
    print(f"  stone {14 + 4 * b} to {17 + 4 * b}: {100 * sum(map(bool, x)) / len(x):.1f}% of {len(x)}")
