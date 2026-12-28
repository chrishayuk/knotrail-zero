"""Cross-check fixed comparisons, reconstruct gains and sample whole boards."""
from collections import Counter
from pathlib import Path
from random import Random
from sys import argv, float_info

from frozen import check

out = Path(argv[1]) if len(argv) > 1 else Path("results/handoff-replica")
seeds = "101 102 103 1 2 3".split()
methods = "entry frozen a b".split()
order = [[s, m] for s in seeds for m in methods]
prior = set()
for study in ["achievable", "realise", "handoff"]:
    path = Path("results") / study
    check(path / "freeze.sha256")
    prior.update((path / "streams.txt").read_text().split())
check(out / "freeze.sha256")


def rows(name, path=out):
    data = (path / (name + ".txt")).read_text().splitlines()
    return [line.split() for line in data[1:]]


def total(seq):
    return [sum(c) for c in zip(*seq, strict=True)]


def calibration():
    closed = set()
    for method in methods[1:]:
        path = Path("results/handoff") if method == "frozen" else out / method
        for s in seeds:
            threshold = float(dict(rows(f"selected-{s}", path))["history"])
            best_t = float_info.max
            original = None
            for scope, n, old, t, won, kept, censored in rows(f"trials-{s}", path):
                if scope != "history":
                    continue
                n, old, won, kept, censored = map(int, [n, old, won, kept, censored])
                if original is None:
                    original = old
                    best = old, old
                assert n == 768 and old == original and 0 <= kept <= old <= n
                assert kept <= won <= n - censored <= n
                if kept * 100 >= 99 * old and (won, kept) > best:
                    best = won, kept
                    best_t = float(t)
            assert original is not None and best_t == threshold
            if best_t == float_info.max:
                closed.add((s, method))
            print("Calibration", s, method, original, *best, "closed" if (s, method) in closed else "open")
    return closed


def joint(i, closed):
    counts = Counter()
    for s, *numbers in rows(f"joint-{i}"):
        *flags, n = map(int, numbers)
        assert s in seeds and len(flags) == 6 and set(flags) <= {0, 1} and n > 0
        bank, original, entry, *_ = flags
        assert bank or not (entry or original)
        for m, w in zip(methods, flags[2:], strict=True):
            if (s, m) in closed:
                assert w == entry
            counts[s, m, "n"] += n
            items = [bank, original, entry, w, w and original, w and entry,
                     w and not entry, not w and entry, w and not bank]
            for j, value in enumerate(items):
                counts[s, m, j] += value * n
    data = rows(f"panel-{i}")
    assert [r[:2] for r in data] == order
    for s, m, *v in data:
        assert counts[s, m, "n"] == 600
        assert list(map(int, v)) == [counts[s, m, j] for j in range(9)]
    return {(s, m): list(map(int, v)) for s, m, *v in data}


def interval(groups, k, seed):
    rng = Random(seed)
    draws = sorted(sum(sum(rng.choices(v, k=len(v))) for v in groups) / k
                   for _ in range(4000))
    return tuple(round(x, 4) for x in (sum(map(sum, groups)) / k, draws[100], draws[3900]))


def panels(closed):
    keys = (out / "streams.txt").read_text().split()
    assert len(keys) == len(set(keys)) == 8 and prior.isdisjoint(keys)
    draws = rows("draws")
    assert len(draws) == 8
    groups, studies = [], []
    print("Panel", *methods)
    for i, (panel, start, end) in enumerate(draws):
        assert int(panel) == i and int(end) - int(start) == 600
        if i:
            assert draws[i-1][2] == start
        study = joint(i, closed)
        studies.append(study)
        group = []
        for line in rows(f"clusters-{i}"):
            *wins, n = map(int, line)
            assert n > 0 and len(wins) == 4 and 0 <= min(wins) <= max(wins) <= 6
            group.extend([wins] * n)
        assert len(group) == 600
        assert total(group) == [sum(study[s, m][3] for s in seeds) for m in methods]
        groups.append(group)
        print(i, *total(group))
    for s in seeds:
        print("History", s, *(sum(p[s, m][3] for p in studies) for m in methods))
    print("Method bank original entry won kept_original kept_entry gained lost beyond_five")
    passed = True
    for i, m in enumerate(methods):
        sums = total(p[s, m] for p in studies for s in seeds)
        print(m, *sums)
        if i >= 2:
            passed &= sums[3] > sums[2] and sums[5] * 100 >= 99 * sums[2]
    for i, m in enumerate(methods[1:], 1):
        delta = [[v[i] - v[0] for v in g] for g in groups]
        print("Paired", m, *interval(delta, 1, 235020))
    delta = [[v[2] + v[3] - 2*v[0] for v in g] for g in groups]
    mean = interval(delta, 2, 235020)
    print("Paired mean refit", *mean)
    print("Replication", "pass" if passed and mean[1] > 0 else "fail")


def matches(closed):
    streams = []
    for key in range(235010, 235020):
        data = rows(f"play-{key}")
        assert [r[:2] for r in data] == order
        sample = {}
        for s, m, *v in data:
            w, d, l, calls, switches = map(int, v[:5])
            assert w + d + l == 4802 and 0 <= switches <= calls and min(w, d, l) >= 0
            sample[s, m] = [w, d, l, calls, switches, float(v[5])]
            if (s, m) in closed or m == "entry":
                assert switches == 0 and sample[s, m][:5] == sample[s, "entry"][:5]
        streams.append(sample)
    print("Method games score% decisions sixth cpu_us_per_decision")
    for m in methods:
        w, d, l, calls, switches, cpu = total(p[s, m] for p in streams for s in seeds)
        n = w + d + l
        print(m, n, round(100*(w+d/2)/n, 4), calls, switches, round(cpu/calls, 4))

    def score(p, s, m):
        w, d = p[s, m][:2]
        return 100 * (w + d/2) / 4802
    for s in seeds:
        print("Score", s, *(round(sum(score(p, s, m) for p in streams)/10, 4) for m in methods))
    for name, subset in [("frozen", ["frozen"]), ("a", ["a"]), ("b", ["b"]), ("mean", ["a", "b"])]:
        delta = [sum(score(p, s, m) - score(p, s, "entry") for s in seeds for m in subset)
                 / (6*len(subset)) for p in streams]
        print("Paired pp", name, *interval([delta], 10, 235021), "positive", sum(d > 0 for d in delta))


gates = calibration()
panels(gates)
matches(gates)
