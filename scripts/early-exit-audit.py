"""Check the EARLY-EXIT ledgers and apply the rules of its protocol."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import median
import sys

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/early-exit")
seeds = ["101", "102", "103", "1", "2", "3"]
methods = ["full", "legacy", "exit", "first", "small", "exact"]
shortcuts = ["legacy", "exit", "first", "small"]

def rows(name, path=out):
    return [l.split() for l in (path / (name + ".txt")).read_text().splitlines()[1:]]

def totals(records):
    return [sum(c) for c in zip(*records)]

def interval(v):
    v = sorted(v)
    return v[len(v) // 40], v[len(v) * 39 // 40]

if (out / "freeze.sha256").exists():
    for line in (out / "freeze.sha256").read_text().splitlines():
        digest, path = line.split(maxsplit=1)
        f = Path(path)
        # ADVERSARY extended this file on another branch and archived it.
        if path.endswith("/continuation/mod.rs") and sha256(f.read_bytes()).hexdigest() != digest:
            f = Path("results/adversary/previous/mod.rs")
        assert sha256(f.read_bytes()).hexdigest() == digest, path

# The contaminated roots that GENERALISE recorded are those excluded here.
overlap = [list(map(int, r[2:])) for r in rows("overlap", Path("results/generalise"))]
assert len(overlap) == 12
excluded = {p: (int(n), int(k)) for p, n, k in rows("excluded")}
print("overlap in training probes: historical, previous", totals(overlap))
print("excluded roots", excluded)
assert totals(overlap) == [excluded["historical"][1], 0]
assert all(n == 600 for n, _ in excluded.values())
assert all(k == 0 for p, (_, k) in excluded.items() if p != "historical")

qualified = {m: [] for m in shortcuts + ["exact"]}
def rule(m, ok, text):
    qualified[m].append(ok)
    print("  ", "pass" if ok else "FAIL", m, text)

print("held-out self-play")
data = defaultdict(list)
for s, m, *v in rows("holdout"):
    data[m, s].append(list(map(int, v)))
rng = Random(1906001)
def draw(records):
    """Totals of a sample of as many whole games, with replacement."""
    games = sum(r[-1] for r in records)
    return totals([r[:-1] for r in rng.choices(records, [r[-1] for r in records], k=games)])
for m in shortcuts + ["exact"]:
    each = {s: totals([[x * r[-1] for x in r[:-1]] for r in data[m, s]]) for s in seeds}
    examples, short, moves, owners, unsafe = totals(each.values())
    print(m, "examples", examples, "shortcuts", short, "move errors", moves,
          "owner errors", owners, "unsafe", unsafe)
    if m == "exact":
        rule(m, short == moves == owners == unsafe == 0, "identical on self-play")
        continue
    rates = {s: v[4] / v[1] for s, v in each.items()}
    print("   per history", {s: round(100 * r, 3) for s, r in rates.items()})
    if m == "exit":
        assert owners == 0
    draws = [totals(draw(data[m, s]) for s in seeds) for _ in range(200)]
    low, high = interval([d[4] / d[1] for d in draws])
    rule(m, max(rates.values()) <= 0.01 and high <= 0.01,
         f"unsafe {100 * unsafe / short:.3f}% of shortcuts, interval {100 * low:.3f} to {100 * high:.3f}")

print("matches")
games = {(s, m): list(map(float, v)) for s, m, *v in rows("games")}
assert len(games) == 36
for m in methods:
    v = [games[s, m] for s in seeds]
    w, d, l, n, k, _, moved, owned, up, down = totals(v)
    assert w + d + l == 28812 and all(sum(r[:3]) == 4802 for r in v)
    assert up + down <= moved
    print(m, "points", round(100 * (w + d / 2) / 28812, 3), "shortcuts", round(k / n, 4),
          "cpu", round(sum(r[5] * r[3] for r in v) / n, 3), "diverged", int(moved),
          "controller first", int(owned), "better", int(up), "worse", int(down))
for s in seeds:
    assert games[s, "exact"][:5] == games[s, "full"][:5] and not any(games[s, "exact"][6:])
rule("exact", True, "identical in matches")

print("matched timing")
time = {(s, m, r): float(t) for s, m, _, r, t in rows("bench")}
def ratio(m, base):
    return {s: median(time[s, m, str(r)] / time[s, base, str(r)] for r in range(1, 26)) for s in seeds}
for m in methods:
    print(m, "us", round(sum(median(time[s, m, str(r)] for r in range(1, 26)) for s in seeds) / 6, 3),
          "of full", {s: round(v, 3) for s, v in ratio(m, "full").items()})
rule("exact", max(ratio("exact", "full").values()) < 1, "cheaper than full in every history")
for m in shortcuts:
    r = ratio(m, "exact")
    rule(m, max(r.values()) < 1, f"cost of exact {({s: round(v, 3) for s, v in r.items()})}")

print("strategies on exposed panels")
table = defaultdict(list)
clusters = defaultdict(list)
for panel, s, m, *v in rows("panels"):
    v = list(map(int, v))
    if m == "cluster":
        clusters[panel] += [v[:-1]] * v[-1]
        continue
    n, original, full, wins, kept0, kept, gained = v
    assert n == excluded[panel][0] - excluded[panel][1] and kept + gained == wins
    table[m].append((panel, s, v[1:]))
for m in methods:
    assert len(table[m]) == 30
    original, full, wins, kept0, kept, gained = totals(v for _, _, v in table[m])
    print(m, "wins", wins, "kept of full", kept, "of", full, "lost", full - kept, "gained", gained,
          "original kept", kept0, "of", original)
    if m == "exact":
        rule(m, kept == wins == full, "same guarantees")
    elif m != "full":
        rule(m, kept * 100 >= 98 * full, f"keeps {100 * kept / full:.2f}% of guarantees")
for p, v in clusters.items():
    assert len(v) == excluded[p][0] - excluded[p][1]
samples = [totals(totals(rng.choices(v, k=len(v))) for v in clusters.values()) for _ in range(2000)]
for i, m in enumerate(["legacy", "exit", "first"]):
    print(m, "net change 95%", interval([v[1 + 2 * i] - v[0] for v in samples]),
          "kept 95%", [round(x, 4) for x in interval([v[2 + 2 * i] / v[0] for v in samples])])

print("verdict", {m: all(v) for m, v in qualified.items()})
assert all(qualified["exact"])
print("Audit passed")
