"""Audit published TRUST evidence without restoring the original training histories."""
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from sys import argv
from frozen import check

if not __debug__:
    raise RuntimeError("Enable assertions")
out = Path(argv[1]) if len(argv) > 1 else Path("results/trust")
seeds = [101, 102, 103, 1, 2, 3]
thresholds = [1, 2, 5, 10, 25, 50]
methods = ["full", *[f"n{i}" for i in thresholds], "draft", "adaptive"]
names = ["entry", "ab", "archive", *methods]
populations = ["fit", "wave0", "wave1"]
prior = Path("results/interfere")
for p in ["achievable", "realise", "handoff", "handoff-replica", "accumulate", "behaviour", "interfere", "trust"]:
    check(Path("results") / p / "freeze.sha256")
check("results/accumulate/players.sha256")


def rows(name):
    return [l.split() for l in (out / f"{name}.txt").read_text().splitlines()[1:]]


def sums(data):
    return [sum(v) for v in zip(*data, strict=True)]


def qualification():
    excluded = 7_096_370
    for i, row in enumerate(rows("populations")):
        w, arm, size, attempts, n = map(int, row)
        assert (w, arm) == divmod(i, 2) and attempts >= size == 4096
        excluded += size
        assert n == excluded
    assert excluded == 7_112_754
    records, counts = {}, Counter()
    stats = defaultdict(list)
    print("History draft leaves, fit, wave 0, wave 1 (gains/losses), accepted")
    for s in seeds:
        leaves = [list(map(int, r)) for r in rows(f"support-{s}")]
        records[s] = leaves
        for i, (j, cell, act, roots, games, fam, g, h, draft) in enumerate(leaves):
            assert i == j and 0 <= cell < 1248 and 0 <= act < 10
            assert roots >= games >= fam >= 0
            assert draft == int(fam > 0 and g > 0 and h == 0)
            counts[fam] += 1
        sizes = {"full": len(leaves), "draft": sum(r[-1] for r in leaves)}
        for k in thresholds:
            sizes[f"n{k}"] = sum(r[5] >= k for r in leaves)
        scores = {}
        for pop, arm, m, n, b, g, l, w in rows(f"scores-{s}"):
            n, b, g, l, w = map(int, (n, b, g, l, w))
            assert w == b + g - l and 0 <= l <= b
            assert not (n == 0 and g + l)
            scores[pop, int(arm), m] = [n, b, g, l, w]
            stats[m, pop, int(arm)].append([n, b, g, l, w])
        assert len(scores) == 45
        draft = [sums(v[2:4] for (pop, _, m), v in scores.items()
                      if pop == p and m == "draft") for p in populations]
        accepted = all(g and not l for g, l in draft)
        print(s, sizes["draft"], *(f"{g}/{l}" for g, l in draft), int(accepted))
        sizes["adaptive"] = sizes["draft"] if accepted else 0
        for (pop, a, m), row in scores.items():
            assert row[0] == sizes[m] and row[1] == scores[pop, a, "full"][1]
            if m == "adaptive" and accepted:
                assert row == scores[pop, a, "draft"]
        for m in methods:
            data = (out / "rules" / f"{s}-{m}.txt").read_bytes()
            assert (data == b"exceptions-v1\n") == (sizes[m] == 0)
            if m == "full":
                assert data == (prior / "rules" / f"{s}-lock10.txt").read_bytes()
            if m == "adaptive" and accepted:
                assert data == (out / "rules" / f"{s}-draft.txt").read_bytes()
    print("Acquisition support by family count", sorted(counts.items()))
    print("Minimum support, leaves by root/game/family")
    for k in thresholds:
        print(k, *(sum(r[j] >= k for v in records.values() for r in v) for j in (3, 4, 5)))
    print("Population source method leaves AB gains losses wins")
    for p in populations:
        for a in ([0] if p == "fit" else [0, 1, "both"]):
            for m in methods:
                totals = sums(stats[m, p, 0 if a == "both" else a])
                if a == "both":
                    totals[1:] = sums([totals[1:], sums(stats[m, p, 1])[1:]])
                print(p, a, m, *totals)
    return records


def exam(records):
    assert len(set((out / "streams.txt").read_text().split())) == 4
    assert [list(map(int, r)) for r in rows("draws")] == [
        [i, 7112754 + 600*i, 7113354 + 600*i] for i in range(4)]
    totals = defaultdict(list)
    mirrors = defaultdict(list)
    by = {}
    attribution = defaultdict(list)
    for s in seeds:
        audit = rows(f"audit-{s}")
        assert len(audit) == 4 * len(names)
        for m, p, *data in audit:
            v = list(map(int, data))
            w, ka, ga, la, ke, ge, le, old, recovered, new, comp, early, kept, g, l = v
            assert w == ka + ga == ke + ge and old <= recovered and ge == recovered + new
            assert comp <= ge and kept <= min(w, early) and (g, l) == (ga, la)
            by[s, m, int(p)] = v
            totals[m].append(v)
        for m in names:
            for p in range(4):
                v = by[s, m, p]
                assert v[1] + v[3] == by[s, "ab", p][0]
                assert v[4] + v[6] == by[s, "entry", p][0]
                if m in methods and (out / "rules" / f"{s}-{m}.txt").stat().st_size == 14:
                    assert v == by[s, "ab", p]
        original = Path("results/trust/previous") / f"mirror-{s}.txt"
        original_rows = [r.split() for r in original.read_text().splitlines()[1:]]
        current = rows(f"mirror-{s}")
        assert len(current) == 10 and [r[:-1] for r in current] == original_rows
        for m, *data in current:
            v = list(map(int, data))
            assert v[0] == sum(by[s, m, p][0] for p in range(4))
            assert v[3] == sum(by[s, m, p][2] for p in range(4))
            assert v[2] <= min(v[0], v[1]) and v[5] <= v[4] <= v[3]
            assert v[8] <= v[7] <= v[6] and v[10] <= v[9] <= v[6]
            mirrors[m].append(v)
        for leaf, line in zip(records[s], rows(f"attribution-{s}"), strict=True):
            i, g, h = map(int, line)
            assert i == leaf[0]
            k = max(k for k in [0, *thresholds] if k <= leaf[5])
            attribution[k].append([1, leaf[6], leaf[7], g, h, int(g > 0), int(h > 0)])
    print("Support floor leaves wave0_gain wave0_loss sealed_gain sealed_loss helpful harmful")
    for k, v in sorted(attribution.items()):
        print(k, *sums(v))
    print("Method wins kept_ab added_ab lost_ab kept_entry added_entry lost_entry historic896 recovery discovery composition old kept_old")
    for m in names:
        print(m, *sums(totals[m])[:13])
    print("History method wins kept_ab gains losses")
    for s in seeds:
        for m in names[1:]:
            print(s, m, *sums(by[s, m, p] for p in range(4))[:4])
    print((out / "mirror-1.txt").read_text().splitlines()[0])
    for m, v in mirrors.items():
        assert len(v) == 6
        print(m, *sums(v))
    groups = [[] for _ in range(4)]
    assert (out / "clusters.txt").read_text().splitlines()[0].split()[1:-1] == names
    for p, *counts, n in rows("clusters"):
        values = dict(zip(names, map(int, counts), strict=True))
        assert 0 <= min(values.values()) <= max(values.values()) <= 6 and int(n) > 0
        groups[int(p)].extend([values] * int(n))
    print("Method panel net changes, total change, paired 95% interval, lossless improvement")
    for m in names:
        rng = Random(239103)
        sim = [0] * 4000
        diff = []
        for p, group in enumerate(groups):
            assert len(group) == 600
            assert sum(v[m] for v in group) == sum(by[s, m, p][0] for s in seeds)
            delta = [v[m] - v["ab"] for v in group]
            diff.append(sum(delta))
            if any(delta):
                for i in range(4000):
                    sim[i] += sum(rng.choices(delta, k=600))
        sim.sort()
        print(m, *diff, sum(diff), sim[100], sim[3900], int(sim[100] > 0 and sums(totals[m])[3] == 0))


def games():
    scores = defaultdict(list)
    for key in range(239100, 239103):
        batch = rows(f"play-{key}")
        assert len(batch) == len({(s, m) for s, m, *_ in batch}) == 48
        for s, m, w, d, l, c, cpu in batch:
            assert int(s) in seeds and int(w) + int(d) + int(l) == 4802
            scores[m].append([4802, int(w) + int(d)/2, int(c), float(cpu)])
    print("Method games score_percent thread_us_per_decision")
    for m, v in scores.items():
        assert len(v) == 18
        n, points, calls, cpu = sums(v)
        print(m, n, round(100*points/n, 4), round(cpu/calls, 4))


def probe(records):
    groups = defaultdict(dict)
    for row in rows("probe"):
        s, w, a, i, *v = map(int, row)
        assert records[s][i][-1] == 1 and len(v) == 6
        assert (w, a) not in groups[s, i]
        groups[s, i][w, a] = v
    print("Accepted history leaf address families wave alone_gain alone_loss minus_gain minus_loss necessary sufficient")
    for s in seeds:
        accepted = (out / "rules" / f"{s}-adaptive.txt").stat().st_size > 14
        for i, cell, _, _, _, n, _, _, draft in records[s]:
            assert ((s, i) in groups) == bool(accepted and draft)
            if accepted and draft:
                assert len(groups[s, i]) == 4
                for w in range(2):
                    print(s, i, cell, n, w, *sums(groups[s, i][w, a] for a in range(2)))


if __name__ == "__main__":
    data = qualification()
    probe(data)
    exam(data)
    games()
