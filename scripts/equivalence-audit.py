"""Reconstruct paired counts from the complete per-root ledgers."""
from collections import Counter, defaultdict
from csv import DictReader
from pathlib import Path
from random import Random
from sys import argv
from frozen import check

if not __debug__:
    raise RuntimeError("Enable assertions")
out = Path(argv[1])
seeds = (101, 102, 103, 1, 2, 3)
check(Path("results/equivalence/freeze.sha256"))


def read(label):
    with (out / f"{label}.txt").open() as f:
        for row in DictReader(f, delimiter=" "):
            assert None not in row and None not in row.values()
            yield {k: int(v) if v.isdigit() else v for k, v in row.items()}


def table(keys, rows):
    print(*keys)
    for name, values in rows.items():
        print(name, *(values[k] for k in keys[1:]))


oracle = Counter()
cases = defaultdict(Counter)
for s in seeds:
    oracle.update(next(read(f"oracle-{s}")))
    for r in read(f"cases-{s}"):
        n = cases[r["kind"]]
        n["count"] += 1
        n["at_root"] += r["decision"] == 1
        n["incoming_diff"] += r["bad_in"] != r["good_in"]
        n["route_diff"] += r["bad_route"] != r["good_route"]
        n["new_offer"] += 1-r["offered_aligned"]
        n["new_top_only"] += r["compromise"] and not r["native"] and not r["imported"]
        for k in ("owner_aligns", "same_cell", "same_five", "same_entry", "direct",
                  "single", "owner_only", "native", "imported", "compromise"):
            n[k] += r[k]
        assert r["bad_move"] != r["good_move"]
        assert max(r["bad_in"], r["good_in"], r["bad_out"], r["good_out"]) <= 5
        assert r["owner_only"] <= r["single"]
print(*oracle)
print(*oracle.values())
assert list(oracle.values()) == [735, 1124, 556, 1303, 1711, 321, 179, 138, 986]
table(["kind", *cases["beyond"]], cases)
assert cases["mirror"]["same_five"] == 138
assert cases["beyond"]["count"] == 321
print("training")
fit = [r for s in seeds for r in read(f"fit-{s}")]
for k in ("roots", "ab", "ten", "quarter", "shared"):
    print(k, sum(r[k] for r in fit))
terms = [r for s in seeds for r in read(f"terms-{s}")]
print("slots", len(terms), "shared", sum(t["share"] for t in terms))


def study(stage):
    methods = [r["method"] for r in read(f"{stage}-methods")]
    assert len(set(methods)) == 18 and methods[:2] == ["ab", "shared"]
    totals = defaultdict(Counter)
    root_totals = defaultdict(Counter)
    for s in seeds:
        rows = list(read(f"{stage}-{s}"))
        assert len(rows) == 2400
        for idx, r in enumerate(rows):
            assert (r["panel"], r["index"]) == divmod(idx, 600)
            a, b = r["wins"] & 1, (r["wins"] >> 1) & 1
            for i, m in enumerate(methods):
                w, z, same = ((r[k] >> i) & 1 for k in ("wins", "reflected", "same_move"))
                root_totals[idx][m] += w
                gain = w and not a and not b
                t = totals[m]
                t["wins"] += w
                t["mirrored"] += z
                t["both"] += w*z
                t["same_first"] += same
                t["kept_ab"] += w*a
                t["lost_ab"] += a*(1-w)
                t["add_ab"] += w*(1-a)
                t["restore_ab_only"] += a*(1-b)*w
                t["lost_shared"] += b*(1-w)
                t["outside_union"] += gain
                t["known896"] += gain and r["known_outside_union"]
                t["absent896"] += gain and not r["known_outside_union"]
                t[f"s{s}"] += w
    print(stage)
    table(["method", *totals["ab"]], totals)
    if stage == "spent":
        assert [totals[m]["wins"] for m in methods[:2]] == [735, 1124]
        assert totals["shared"]["kept_ab"] == 556
        assert totals["shared"]["both"] == 986
    else:
        for left, right in [("frame", "shared"), ("shared", "ab"), ("tied100", "plain_pool")]:
            rng = Random(241230)
            ds = [root_totals[i][left]-root_totals[i][right] for i in range(2400)]
            panels = [ds[i:i+600] for i in range(0, 2400, 600)]
            estimates = sorted(sum(sum(rng.choices(p, k=600)) for p in panels) for _ in range(4000))
            print(left, "minus", right, sum(ds), "paired_95pct", estimates[99], estimates[3899],
                  "panel_deltas", *map(sum, panels))
    return methods


methods = study("spent")
assert study("exam") == methods
print("simulations name games score_percent cpu_us_per_move per_history_percent")
for sims in (30, 50, 100, 300, 1000, 0):
    keys = [241110] if not sims else range(241100, 241103)
    stats = defaultdict(Counter)
    for key in keys:
        for row in read(f"{'ladder' if sims else 'play'}-{key}"):
            if sims and row["simulations"] != sims:
                continue
            t = stats[row["player"]]
            assert row["wins"]+row["draws"]+row["losses"] == 4802
            t["calls"] += row["calls"]
            t["us"] += float(row["cpu_us"])
            t[row["history"]] += row["wins"]+.5*row["draws"]
            t["n"] += 1
    for name in (methods if not sims else methods[:2]):
        t = stats[name]
        assert t["n"] == 6*len(keys)
        by_seed = [t[s]*100/(4802*len(keys)) for s in seeds]
        print(sims or "100_trial", name, t["n"]*4802, f"{sum(by_seed)/6:.3f}",
              f"{t['us']/t['calls']:.3f}", *(f"{p:.2f}" for p in by_seed))
timing = list(read("cost"))
assert len(timing) == 6
checks = sum(v["comparisons"] for v in timing)
calls = sum(v["calls"] for v in timing)
print("equivalent_options", checks, "microseconds_per_call", calls,
      *(f"{sum(float(v[k]) for v in timing)/calls:.3f}" for k in ("unfused_us", "fused_us")))
