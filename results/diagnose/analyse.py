"""First mistakes, what they cost, and their groups. Writes mistakes.csv and summary.json."""
import csv, gzip, json, random, statistics, sys
from collections import Counter, defaultdict
sys.path.insert(0, "results/diagnose")
from board import *

HERE = Path("results/diagnose")
NUM = {"L": -1, "D": 0, "W": 1, "X": None}
COST = {(1, 0): "win to draw", (1, -1): "win to loss", (0, -1): "draw to loss"}
values = {}
for l in gzip.open(WORK / "values.gz", "rt"):
    k, _, v = l.split()
    values[k] = [NUM[c] for c in v]


def moves_of(line):
    k, turned = key(line)
    return k, values[k][::-1] if turned else values[k]


# Every decision, and a check that each value is what the solved successors say.
first, decisions, checked = [], defaultdict(list), 0
for g, (record, names, opening, line) in enumerate(games()):
    seen = [False, False]
    for i in range(len(opening), len(line)):
        k, v = moves_of(line[:i])
        seat, m = i % 2, int(line[i])
        best, got = max(x for x in v if x is not None), v[m]
        after = line[: i + 1]
        won = winner(after)
        if won is not None:
            assert got == 1 and i == len(line) - 1
        elif len(after) < 42:
            assert got == -max(x for x in moves_of(after)[1] if x is not None), after
        checked += 1
        legal = [x for x in v if x is not None]
        kept = got == best
        decisions[record, names[seat], names[1 - seat]].append(
            (k, 6 - m if key(line[:i])[1] else m, kept, sum(x == best for x in legal) / len(legal), g, opening))
        if not kept and not seen[seat]:
            seen[seat] = True
            first.append(dict(record=record, game=g, player=names[seat], opponent=names[1 - seat], opening=opening,
                              before=line[:i], played=m, turn=i + 1, cost=COST[best, got]))
    for seat in 0, 1:
        if not seen[seat]:
            first.append(dict(record=record, game=g, player=names[seat], opponent=names[1 - seat], opening=opening,
                              before="", played=-1, turn=0, cost="none"))
print(checked, "decisions, each value agrees with its successors")

# Groups, for the first mistakes of Zero.
ours = [f for f in first if f["player"] == "zero" and f["turn"]]
spots = sorted({f["before"] for f in ours})
exact = dict(zip(spots, solve(spots, exact=True)))


def reach(line, scores, m):
    """Stones that the winner needs from here: for a win that was there, and for
    the opponent after the move that was played."""
    n, best = len(line), max(x for x in scores if x is not None)
    mine = 22 - best - n // 2 if best > 0 else None
    theirs = 22 + scores[m] - (n + 1) // 2 if scores[m] < 0 else None
    return mine, theirs


memo = {}


def follow(starts, far):
    """Best play from each line to the end, all at once."""
    done, now = {}, {s: s for s in starts}
    while now:
        need = sorted({l for l in now.values() if l not in memo})
        memo.update(zip(need, solve(need, exact=True)))
        later = {}
        for s, l in now.items():
            v = memo[l]
            best = max(x for x in v if x is not None)
            m = min((c for c in range(7) if v[c] == best), key=lambda c: (-abs(c - 3) if far else abs(c - 3), c))
            l += str(m)
            if winner(l) is not None or len(l) == 42:
                done[s] = l
            else:
                later[s] = l
        now = later
    return done


def at_once(line):
    """Whether the player who is not to move could win with one stone."""
    h, n = Counter(line), len(line)
    for c in "0123456":
        if h[c] < 6:
            cells = line + c
            # The same board with the other player to move: judge the stone by hand.
            if wins_as(line, int(c), 1 - n % 2):
                return True
    return False


def wins_as(line, x, who):
    cells, height = {}, [0] * 7
    for i, c in enumerate(map(int, line)):
        cells[c, height[c]] = i % 2
        height[c] += 1
    y = height[x]
    for dx, dy in (1, 0), (0, 1), (1, 1), (1, -1):
        n = 1
        for s in 1, -1:
            k = 1
            while cells.get((x + s * k * dx, y + s * k * dy)) == who:
                n, k = n + 1, k + 1
        if n >= 4:
            return True
    return False


for f in ours:
    v, m = exact[f["before"]], f["played"]
    f["mine"], f["theirs"] = reach(f["before"], v, m)
    f["near"] = min(x for x in (f["mine"], f["theirs"]) if x is not None)
    best = max(x for x in v if x is not None)
    top = min((c for c in range(7) if v[c] == best), key=lambda c: (abs(c - 3), c))
    f["proof"] = f["before"] + str(top if f["cost"] == "win to draw" else m)
    f["rest"] = ""
starts = sorted({f["proof"] for f in ours if winner(f["proof"]) is None})
lines = {far: follow(starts, far) for far in (False, True)}


def zugzwang(f, far):
    """(the winning stone is on the one the loser just played, and the loser was not blocking)"""
    l = lines[far].get(f["proof"])
    if l is None or winner(l) is None:
        return False, False
    on = l[-1] == l[-2]
    return on, on and not at_once(l[:-2])


def group(f, limit=4, far=False, strict=False):
    if f["near"] <= limit:
        return "tactic"
    if f["turn"] <= 13:
        return "opening"
    return "parity" if zugzwang(f, far)[strict] else "other"


for f in ours:
    f["group"] = group(f)
    f["zugzwang"], f["pure"] = zugzwang(f, False)
    f["rest"] = lines[False].get(f["proof"], f["proof"])
with open(WORK / "first.json", "w") as out:
    json.dump(first, out)


def share(xs):
    c = Counter(xs)
    n = sum(c.values())
    return {k: [v, round(100 * v / n, 2)] for k, v in sorted(c.items(), key=lambda x: -x[1])}


def interval(pairs):
    """The mean with its 95% range, over openings."""
    by = defaultdict(list)
    for o, x in pairs:
        by[o].append(x)
    sums = [(sum(v), len(v)) for v in by.values()]
    rng, mean = random.Random(1), 100 * sum(a for a, _ in sums) / sum(b for _, b in sums)
    boot = []
    for _ in range(400):
        s = rng.choices(sums, k=len(sums))
        boot.append(100 * sum(a for a, _ in s) / sum(b for _, b in s))
    boot.sort()
    return [round(mean, 2), round(boot[10], 2), round(boot[389], 2)]


out = dict(decisions=checked, sides={}, keeps={})
groups = defaultdict(list)
for f in first:
    groups[f["record"], f["player"], f["opponent"]].append(f)
for name, fs in groups.items():
    made = [f for f in fs if f["turn"]]
    out["sides"][" ".join(name)] = dict(
        games=len(fs), with_mistake=interval((f["opening"], f["turn"] > 0) for f in fs), none=len(fs) - len(made),
        turns=statistics.quantiles([f["turn"] for f in made], n=4), cost=share(f["cost"] for f in made))


def keeps(ds):
    once = {}
    for d in ds:
        once.setdefault(d[0], d)
    opened = [d for d in ds if d[3] < 1]
    open_once = [d for d in once.values() if d[3] < 1]
    rate = lambda xs, i: round(100 * sum(x[i] for x in xs) / len(xs), 2)
    return dict(all=[len(ds), rate(ds, 2)], all_distinct=[len(once), rate(once.values(), 2)],
                open=[len(opened), rate(opened, 2), rate(opened, 3)],
                open_range=interval((d[5], d[2]) for d in opened),
                open_distinct=[len(open_once), rate(open_once, 2), rate(open_once, 3)])


who = defaultdict(list)
for (record, a, b), ds in decisions.items():
    who[a] += ds
    out["keeps"][f"{record} {a} {b}"] = keeps(ds)
out["keeps_by_player"] = {a: keeps(ds) for a, ds in who.items()}
by = defaultdict(list)
for d in {d[0]: d for d in who["zero"] if d[3] < 1}.values():
    by[d[0].count("0") + d[0].count("1")].append(d)
out["zero_by_stones"] = {n: [len(x), round(100 * sum(d[2] for d in x) / len(x), 2), round(100 * sum(d[3] for d in x) / len(x), 2)] for n, x in sorted(by.items())}
distinct = list({(key(f["before"])[0], f["group"]): f for f in ours}.values())
out["groups"] = dict(
    games=share(f["group"] for f in ours), distinct=share(f["group"] for f in distinct),
    tactic_parts=share("win at once missed" if f["mine"] == 1 else "win at once allowed" if f["theirs"] == 1 else f"{f['near']} stones" for f in ours if f["group"] == "tactic"),
    limits={l: share(group(f, limit=l) for f in ours) for l in (2, 3, 5)},
    farthest=share(group(f, far=True) for f in ours), strict=share(group(f, strict=True) for f in ours),
    zugzwang_in_opening=share(f["zugzwang"] for f in ours if f["group"] == "opening"),
    cost={g: share(f["cost"] for f in ours if f["group"] == g) for g in ("tactic", "opening", "parity", "other")},
    near=share(f["near"] for f in ours), turns=share(f["turn"] for f in ours),
    forced_end=share(winner(f["rest"]) is not None for f in ours))
json.dump(out, open(HERE / "summary.json", "w"), indent=1)
with gzip.open(HERE / "mistakes.csv.gz", "wt", newline="") as f:
    w = csv.DictWriter(f, ["record", "opponent", "opening", "before", "played", "turn", "cost", "group", "mine", "theirs", "zugzwang", "pure", "rest"], extrasaction="ignore")
    w.writeheader()
    w.writerows(ours)
# What the probe is asked: every distinct open position, its folds, and Zero's own decisions.
mine = {d[0] for d in who["zero"]}
fold = lambda o: random.Random(key(o)[0]).randrange(5)
where = defaultdict(set)
for _, _, opening, line in games():
    for i in range(len(opening), len(line)):
        where[key(line[:i])[0]].add(fold(opening))
with open(WORK / "ask.txt", "w") as f:
    for l in gzip.open(WORK / "values.gz", "rt"):
        k, line, v = l.split()
        if len(set(v) - {"X"}) > 1:
            f.write(f"{line} {v} {''.join(map(str, sorted(where[k])))} {int(k in mine)}\n")
print(json.dumps(out)[:200])
