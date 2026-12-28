"""Audit frozen identities and reconstruct paired memory and controller outcomes."""
from collections import Counter, defaultdict
from csv import DictReader
from pathlib import Path
from random import Random
from sys import argv
from frozen import check

if not __debug__:
    raise RuntimeError("Enable assertions")
out = Path(argv[1])
check(Path("results/context-access/freeze.sha256"))
seeds = (101, 102, 103, 1, 2, 3)
modes = ("matched", "own")
branches = "ABCDEFGHI"
memory = [f"{m}-{a}" for m in modes for a in branches]
controls = "ab shared frame reset sticky vote discard learn compact".split()
names = ["entry", *memory, *controls]


def read(label):
    with (out / f"{label}.txt").open() as f:
        for row in DictReader(f, delimiter=" "):
            assert None not in row and None not in row.values()
            yield row


def table(title, group, keys, order):
    print(title, *keys.split())
    for name in order:
        print(name, *(group[name][k] for k in keys.split()))


def diagnostic():
    totals = Counter()
    for s in seeds:
        rows = list(read(f"source-{s}"))
        assert len(rows) == 2400
        past = Path(f"results/equivalence/exam-{s}.txt").read_text().splitlines()[1:]
        assert len(past) == len(rows)
        for row, old in zip(rows, past):
            assert int(row["native"]) == (int(old.split()[2]) >> 9) & 1
        masks = [m for m in range(32) if all(
            (int(r["sufficient_subsets"]) >> m) & 1 == int(r["native"]) for r in rows)]
        compact = min(masks, key=int.bit_count)
        assert int((out / f"rules/compact-{s}.txt").read_text()) == compact
        print("subset", s, compact, "ids", compact.bit_count(), "exact_subsets", len(masks))
        for i, r in enumerate(rows):
            assert i == int(r["id"])
            j, v, w = [int(r[k]) for k in ("owner", "votes", "outcomes")]
            assert (w >> j) & 1 == int(r["native"])
            assert int(r["native"]) <= int(r["one_vote"]) <= int(r["oracle_vote"]) <= int(r["oracle_free"])
            totals["multi"] += v.bit_count() > 1
            totals["split"] += 0 < (w & v) < v
            totals["any_split"] += 0 < w < 63
            for key in ("native", "reset", "sticky", "one_vote", "oracle_vote", "oracle_free"):
                totals[key] += int(r[key])
    print(*totals)
    print(*totals.values())
    assert totals["native"] == 1022
    training = Counter()
    for s in seeds:
        rows = list(read(f"routing-{s}"))
        assert len(rows) == 500
        for r in rows:
            training.update({k: int(v) for k, v in r.items() if k != "generation"})
    print(*training)
    print(*training.values())


def training():
    stats = defaultdict(Counter)
    waves = defaultdict(Counter)
    for s in seeds:
        for g in (10, 25, 50, 100):
            def full(m):
                return (out / f"rules/{s}-{m}-A-{g}.txt").read_bytes()
            assert full("own") == full("matched")
        for r in read(f"access-{s}"):
            m, a = r["mode"], r["arm"]
            if m == "matched" or a == "A":
                assert int(r["different_inputs"]) == 0
            if int(r["generation"]) == 100:
                t = stats[f"{m}-{a}"]
                if a in "DEFGI":
                    assert int(r["bytes"]) <= 29440
                for k in ("bytes", "prep_us", "train_us", "different_inputs", "l2"):
                    t[k] += float(r[k])/6
        history = list(read(f"progress-{s}"))
        assert len(history) == 104
        for r in history:
            col = "g" + r["generation"]
            a = waves[r["arm"]]
            a[col] += int(r["wins"])
            a[col+"lost"] += int(r["lost"])
    for t in stats.values():
        for k in t:
            t[k] = round(t[k], 3)
    table("mean_per_history", stats, "bytes prep_us train_us different_inputs l2", memory)
    table("spent_memory", waves, "g10 g25 g50 g100 g100lost", ["entry", *memory])
    table("spent_source", waves, "g10 g25 g50 g100 g100lost", controls[2:])


def assess():
    metrics = defaultdict(Counter)
    clusters = {name: [0]*2400 for name in names}
    kept = {name: [0]*2400 for name in memory}
    acquired = {name: [0]*2400 for name in memory}
    for s in seeds:
        rows = list(read(f"exam-{s}"))
        assert len(rows) == 2400
        for i, r in enumerate(rows):
            assert int(r["index"]) == i
            w, m = int(r["guarantees"]), r["opening"]
            assert len(m) == len(names) and len(set(m[21:])) == 1
            prior = bool(int(r["inventory"]) or int(r["early"]) or w & 1 or (w >> 19) & 7)
            for j, name in enumerate(names):
                win = (w >> j) & 1
                baseline = 0 if j < 19 else 21
                original = (w >> baseline) & 1
                ref = 1 if j < 19 else 21
                gained = win and not original
                t = metrics[name]
                t["wins"] += win
                t[f"s{s}"] += win
                if name in kept:
                    kept[name][i] += win and original
                    acquired[name][i] += gained
                    t[f"r{s}"] += win and original
                t["retained"] += win and original
                t["lost"] += original and not win
                t["gain"] += gained
                t["same_opening_gain"] += gained and m[j] == m[baseline]
                t["recovery"] += gained and prior
                t["unseen"] += gained and not prior
                t["vs_ref_moves"] += m[j] != m[ref]
                t["vs_ref_sets"] += win != ((w >> ref) & 1)
                clusters[name][i] += win
    for r in read("play"):
        assert names[int(r["bit"])] == r["arm"]
        t = metrics[r["arm"]]
        w, d, l = [int(r[k]) for k in ("wins", "draws", "losses")]
        assert w+d+l == 4802
        t["points"] += w + d/2
        t["games"] += w+d+l
        t["calls"] += int(r["calls"])
        t["us"] += float(r["cpu_us"])
    for name in names:
        t = metrics[name]
        assert t["games"] == 28812
        t["pct"] = round(100*t["points"]/t["games"], 3)
        t["cpu_us"] = round(t["us"]/t["calls"], 3)
    table("fresh", metrics, "wins retained lost gain same_opening_gain recovery unseen vs_ref_moves vs_ref_sets pct cpu_us s101 s102 s103 s1 s2 s3", names)
    for m in modes:
        print("retained_by_history", *seeds)
        for arm in branches:
            key = m+"-"+arm
            print(key, *(metrics[key][f"r{s}"] for s in seeds))
        for a in "IFDGHC":
            contrast(clusters, m+"-"+a, m+"-A")
        contrast(clusters, m+"-I", m+"-D")
        for label, totals in (("retention", kept), ("acquisition", acquired)):
            for arm in ("A", "D"):
                print(label, end=" ")
                contrast(totals, m+"-I", m+"-"+arm)
    for base in ("reset", "sticky", "frame"):
        contrast(clusters, "learn", base)


def contrast(data, left, right):
    # Resample the paired total across all six histories for each board.
    rng = Random(242011)
    delta = [a-b for a, b in zip(data[left], data[right])]
    panels = [delta[i:i+600] for i in range(0, 2400, 600)]
    ds = sorted(sum(sum(rng.choices(p, k=600)) for p in panels) for _ in range(4000))
    print(left, "minus", right, sum(delta), "paired95", ds[99], ds[3899],
          "panels", *map(sum, panels))


diagnostic()
training()
assess()
