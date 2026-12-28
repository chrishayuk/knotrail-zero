"""Recompute paired SYMMETRY statistics from the public aggregate evidence."""
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from sys import argv
from frozen import check

if not __debug__:
    raise RuntimeError("Enable assertions")
out = Path(argv[1]) if len(argv) > 1 else Path("results/symmetry")
seeds = [101, 102, 103, 1, 2, 3]
methods = "entry ab full reverse aligned reset repeat augment canonical locked opposite shared".split()


def rows(name, base=out):
    return [line.split() for line in (base / f"{name}.txt").read_text().splitlines()[1:]]


def sums(data):
    return [sum(v) for v in zip(*data, strict=True)]


def templates(s):
    lines = (Path("results/accumulate/players") / f"{s}.zero").read_text().splitlines()
    terms = [r.split() for r in lines if r.startswith("move-term ")]
    patterns = [tuple(sorted(tuple(map(int, t.split(","))) for t in r[3:])) for r in terms]
    assert len(patterns) == len(set(patterns))
    weights = [[float(v) for v in l.split()[1:]] for l in lines if l.startswith("prior ")]
    weights.append([float(r[1]) for r in terms])
    assert len(weights) == 5
    return patterns, weights


def syntax():
    data = []
    print("History template slots self_reflected distinct_partner equal_weight_partner missing")
    for s in seeds:
        patterns, weights = templates(s)
        tab = dict(zip(patterns, weights[-1], strict=True))
        n = Counter()
        for term, w in tab.items():
            flipped = tuple(sorted((y, -x, mask) for y, x, mask in term))
            if term == flipped:
                n["self"] += 1
            elif flipped in tab:
                n["paired"] += 1
                n["tied"] += int(w == tab[flipped])
            else:
                n["missing"] += 1
        v = [len(tab), n["self"], n["paired"], n["tied"], n["missing"]]
        data.append(v)
        print(s, *v)
    print("All", *sums(data))


def diagnostics():
    syntax()
    old = Path("results/trust")
    assert (out / "map.txt").read_text().split() == list("6543210")
    print("Games and surviving permutations", rows("discovery"))
    print("Source roots address leaf changed two_eligible two_changed proof_changed wins losses opening_wins")
    waves = defaultdict(list)
    for r in rows("exposure"):
        w, a, *v = map(int, r)
        probe = next(l for l in rows("probe", old) if list(map(int, l[:4])) == [102, w, a, 323])
        assert v[0] == 4096 and v[7:9] == list(map(int, probe[4:6]))
        assert 0 <= v[2] <= v[1] <= v[0] and v[3] <= v[5] <= v[4]
        waves[a].append(v)
    for a in [0, 1]:
        assert len(waves[a]) == 2
        print(a, *sums(waves[a]))
    roots, breaks, fits = [], [], []
    columns = defaultdict(list)
    for s in seeds:
        route, = rows(f"route-{s}")
        root = list(map(int, route))
        assert root[0] == 2400
        assert route[-3:] == rows(f"mirror-{s}", old)[0][1:4]
        roots.append(root)
        lines = [list(map(int, l)) for l in rows(f"breaks-{s}")]
        assert len(lines) == len({l[0] for l in lines}) == root[-3]-root[-1]
        assert all(0 <= l[0] < 2400 and l[1] >= 1 and l[7] <= l[8] for l in lines)
        breaks.extend(lines)
        for i, *data in rows(f"specialists-{s}"):
            v = list(map(int, data))
            assert v[0] == 2400 and v[11] <= min(v[9:11])
            assert v[1] + v[3] + v[6] == v[0]
            columns[int(i)].append(v)
        control, augment = rows(f"fit-{s}")
        assert control[1:-1] == augment[1:-1]
        wins, sites, miss, orig, flip, owner, n = map(int, control[1:-1])
        assert n == 2*(sites-miss)
        assert wins == int(rows(f"scores-{s}", old)[0][-1])
        fits.append([wins, sites, miss, orig, flip, owner, n, int(control[-1]), int(augment[-1])])
    print((out / "specialists-1.txt").read_text().splitlines()[0])
    for j in range(5):
        assert len(columns[j]) == 6
        print(j, *sums(columns[j]))
    print("All", *sums(v for a in columns.values() for v in a))
    print((out / "route-1.txt").read_text().splitlines()[0])
    print(*sums(roots))
    print("Divergence by decision", sorted(Counter(v[1] for v in breaks).items()))
    print("Cases owner_ever_different owner_now_different same_address five_offer any_offer tied order_fix owner_fix single_fix")
    print(len(breaks), *sums([int(r[2] > 0), int(r[3] != r[4]), int(r[5] == r[6]), *r[7:]] for r in breaks))
    print("Group count action_available single_repair")
    for label, pred in [("first", lambda v: v[1] == 1), ("later", lambda v: v[1] > 1),
                        ("missing", lambda v: not v[8]), ("available", lambda v: v[8])]:
        print(label, *sums([1, v[8], v[12]] for v in breaks if pred(v)))
    print("Augmentation wins sites missing_move original_changes reflected_changes missing_owner rows repeat_bytes augmented_bytes")
    print(*sums(fits))


def qualify():
    assert len(set((out / "streams.txt").read_text().split())) == 4
    assert len(rows("draws")) == 4
    for i, line in enumerate(rows("draws")):
        panel, n, fixed, end = map(int, line)
        assert panel == i and n == 600 and 0 <= fixed <= n and end == 7115754+i*n
    by = {}
    totals = defaultdict(list)
    print("Self-reflecting boards", sum(int(l[2]) for l in rows("draws")))
    for s in seeds:
        for m, panel, *data in rows(f"exam-{s}"):
            v = list(map(int, data))
            w, z, both, first, kept, g, l, new, e, ge, le, local, rec, disc, comp, gz, lz = v
            assert kept+g == w == e+ge and both <= min(w, z) and first <= 600
            assert local <= rec and rec+disc == ge and comp <= ge and new <= g
            if m in ("locked", "opposite"):
                assert w == z == both and new == 0
            by[s, m, int(panel)] = v
            totals[m].append(v)
    assert len(by) == len(methods)*24
    for (s, m, i), v in by.items():
        b = by[s, "ab", i]
        assert v[4]+v[6] == b[0] and v[1]+v[16]-v[15] == b[1]
        assert v[8]+v[10] == by[s, "entry", i][0]
        assert by[s, "locked", i][0]+by[s, "opposite", i][0] == b[0]+b[1]
    print((out / "exam-1.txt").read_text().splitlines()[0].replace(" panel", ""))
    for m in methods:
        assert len(totals[m]) == 24
        print(m, *sums(totals[m]))
    print("History method wins reflected both same_first kept_ab gain loss beyond_pair")
    for s in seeds:
        for m in methods:
            print(s, m, *sums(by[s, m, p] for p in range(4))[:8])
    groups = [[] for _ in range(4)]
    assert (out / "clusters.txt").read_text().splitlines()[0].split()[1:-1] == methods
    for p, *values, n in rows("clusters"):
        record = dict(zip(methods, map(int, values), strict=True))
        assert 0 <= min(record.values()) <= max(record.values()) <= 6 and int(n) > 0
        groups[int(p)].extend([record]*int(n))
    print("Comparison panel_differences net paired_95_low paired_95_high")
    for m, ref in [(m, "ab") for m in methods] + [("augment", "repeat"), ("locked", "canonical")]:
        rng = Random(240103)
        sim = [0]*4000
        delta = []
        for p, group in enumerate(groups):
            assert len(group) == 600
            assert sum(r[m] for r in group) == sum(by[s, m, p][0] for s in seeds)
            vals = [r[m]-r[ref] for r in group]
            delta.append(sum(vals))
            for i in range(len(sim)):
                sim[i] += sum(rng.choices(vals, k=len(vals)))
        sim.sort()
        print(f"{m}-{ref}", *delta, sum(delta), sim[100], sim[3900])


def games(start):
    print("Match streams", start, start+1, start+2)
    results = defaultdict(list)
    paired = defaultdict(dict)
    for key in range(start, start+3):
        batch = rows(f"play-{key}")
        assert len(batch) == len({(r[0], r[1]) for r in batch}) == 72
        for s, m, w, d, l, c, cpu in batch:
            assert int(s) in seeds and int(w)+int(d)+int(l) == 4802
            results[m].append([4802, int(w)+int(d)*.5, int(c), float(cpu)])
            paired[int(s), key][m] = (int(w)+int(d)*.5)/4802
    print("Method games score_percent cpu_us")
    for m in methods:
        assert len(results[m]) == 18
        n, points, calls, cpu = sums(results[m])
        print(m, n, round(100*points/n, 4), round(cpu/calls, 4))
    print("History AB shared score_difference_pp stream_deltas_pp")
    for s in seeds:
        vs = [paired[s, k] for k in range(start, start+3)]
        a, b = [100*sum(v[m] for v in vs)/3 for m in ("ab", "shared")]
        print(s, round(a, 3), round(b, 3), round(b-a, 3),
              *(round(100*(v["shared"]-v["ab"]), 3) for v in vs))


if __name__ == "__main__":
    for p in "achievable realise handoff handoff-replica accumulate behaviour interfere trust symmetry".split():
        check(Path("results") / p / "freeze.sha256")
    check("results/accumulate/players.sha256")
    diagnostics()
    qualify()
    games(240100)
    games(240104)
