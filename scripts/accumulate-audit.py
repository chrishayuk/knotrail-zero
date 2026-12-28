"""Audit controller identities, turnover and matched comparisons from aggregates."""
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from sys import argv
from frozen import check

out = Path(argv[1]) if len(argv) > 1 else Path("results/accumulate")
prior = Path("results/handoff-replica")
for name in ["achievable", "realise", "handoff", "handoff-replica"]:
    check(Path("results") / name / "freeze.sha256")
if (out / "freeze.sha256").exists():
    check(out / "freeze.sha256")

seeds = "101 102 103 1 2 3".split()
arms = ["strict", "free"]
methods = "entry historical a b ab hab strict-10 strict-100 strict-500 free-10 free-100 free-500".split()
matched = methods[:6] + ["strict-500", "free-500", "separate"]


def rows(name, path=out):
    records = (path / (name + ".txt")).read_text().splitlines()
    assert records
    return [line.split() for line in records[1:]]


def total(data):
    return [sum(c) for c in zip(*data, strict=True)]


def paired(groups):
    rng = Random(236205)
    estimates = sorted(sum(sum(rng.choices(group, k=len(group))) for group in groups)
                       for _ in range(4000))
    return sum(map(sum, groups)), estimates[100], estimates[3900]


def training():
    published = defaultdict(list)
    print("Fit history roots entry old extra_bytes enabled strict_total accepted free_total accepted")
    for s in seeds:
        n, entry, old, states, size, extra, plan, enabled = map(int, rows("size-"+s)[0])
        assert plan == 1248 and states > n and size > extra
        runs = rows("train-"+s)
        assert len(runs) == 1000
        summary = []
        for arm in arms:
            wins = entry
            trials = [row for row in runs if row[0] == arm]
            assert len(trials) == 500
            for i, row in enumerate(trials, 1):
                step, key, action, changed, gain, loss, accept, k, won, kept, original = map(int, row[1:])
                assert step == i and gain + loss <= changed <= n
                assert accept == (gain > loss and (arm == "free" or not loss))
                if accept:
                    wins += gain-loss
                    published[s, arm].append(step)
                    rows(f"plan-{s}-{arm}-accepted-{k}")
                assert wins == won and k == len(published[s, arm])
                assert 0 <= original <= old and 0 <= kept <= entry
                if arm == "strict":
                    assert kept == entry
                if i in (10, 100, 500):
                    fitted = rows(f"plan-{s}-{arm}-{i}")
                    expected = rows(f"plan-{s}-{arm}-accepted-{k}") if k else []
                    assert fitted == expected
            summary.extend([wins, k])
        assert [r[1:4] for r in runs[:500]] == [r[1:4] for r in runs[500:]]
        print(s, n, entry, old, extra, enabled, *summary)
    return published


def inventory():
    groups = Counter()
    union = Counter()
    for s in seeds:
        old = Counter()
        for i in range(8):
            for who, bank, orig, e, h, a, b, count in rows(f"joint-{i}", prior):
                if who == s and e == "0" and "1" in (h, a, b):
                    old[h, a, b, orig, bank] += int(count)
        actual = Counter()
        for h, a, b, orig, bank, mask, count in rows("origin-"+s):
            actual[h, a, b, orig, bank] += int(count)
            flags = tuple(map(int, [h, a, b, orig, bank]))
            groups[flags[:3]] += int(count)
            for name, flag in [("union", True), ("historical", flags[0]), ("a", flags[1]), ("b", flags[2])]:
                if flag:
                    mask_int = int(mask)
                    union[name, "n"] += int(count)
                    for key, ok in [("old", flags[3]), ("beyond_five", not flags[4]),
                                    ("early", mask_int & 31), ("sixth", mask_int & 32),
                                    ("any", mask_int), ("unseen", not mask_int)]:
                        union[name, key] += int(count)*bool(ok)
        assert actual == old
        catalog = rows(f"inventory-{s}")
        print("Inventory", s, "checkpoints", len(catalog), "acquisitions", sum(old.values()))
        assert all(int(n) == sum(old.values()) and 0 <= int(w) <= int(n) for _, _, n, w in catalog)
    print("Membership H A B count")
    for key in sorted(groups):
        print(*key, groups[key])
    assert sum(groups.values()) == 36
    print("Gains total gen100 outside_five earlier_without_sixth sixth_siblings any_earlier no_match")
    for name in ["historical", "a", "b", "union"]:
        print(name, *(union[name, key] for key in "n old beyond_five early sixth any unseen".split()))


def check_joint(prefix, panel, table):
    counts = Counter()
    totals = Counter()
    old = Counter()
    losses = [0, 0, 0]
    for s, *raw in rows(f"{prefix}-joint-{panel}"):
        o, k, e, h, a, b, ab, hab, st, fr, n = map(int, raw)
        assert s in seeds and n > 0 and all(v in [0, 1] for v in [o, k, e, h, a, b, ab, hab, st, fr])
        totals[s] += n
        old[s, k, o, e, h, a, b] += n
        union = e or h or a or b
        if e and not h:
            losses = [v+n*flag for v, flag in zip(losses, [1, a, b])]
        for m, v in zip(methods[:6]+["strict-500", "free-500"], [e,h,a,b,ab,hab,st,fr], strict=True):
            for j, flag in enumerate([o, k, e, union, v, v and e, v and o, v and not e, e and not v,
                                      v and not e and union, v and not union, v and not k, v and not e and o]):
                counts[s, m, j] += n*flag
    for s in seeds:
        assert totals[s] == 600
        for m in methods[:6]+["strict-500", "free-500"]:
            assert table[s, m] == [counts[s, m, j] for j in range(13)]
    if prefix == "replay":
        expected = Counter()
        for s, *raw in rows(f"joint-{panel}", prior):
            *flags, n = map(int, raw)
            expected[(s, *flags)] += n
        assert old == expected
    return losses


def assess(prefix, panels, published):
    ledger = rows(prefix+"-draws")
    assert len(ledger) == panels
    if prefix == "replay":
        assert ledger == rows("draws", prior)
    else:
        assert ledger[0][1] == rows("replay-draws")[-1][2]
    stats, transitions = defaultdict(list), defaultdict(list)
    lost, samples = [], []
    for i, (id_, lo, hi) in enumerate(ledger):
        assert i == int(id_) and int(hi)-int(lo) == 600
        assert not i or lo == ledger[i-1][2]
        raw = rows(f"{prefix}-{i}")
        assert [r[:2] for r in raw] == [[s,m] for s in seeds for m in methods]
        table = {(s,m):list(map(int,v)) for s,m,*v in raw}
        for (s,m), v in table.items():
            stats[s,m].append(v)
            o,k,e,u,w,kept,old,gain,loss,shared,new,beyond,recovered = v
            assert e-kept == loss and w-kept == gain == shared+new
            assert shared <= u-e and recovered <= min(old, gain) and kept <= min(e,w)
            assert old <= o <= k <= 600 and w <= 600
        lost.append(check_joint(prefix, i, table))
        path = rows(f"{prefix}-path-{i}")
        for s in seeds:
            for arm in arms:
                initial = table[s,"entry"][4]
                prev = intact = initial
                events = [r for r in path if r[:2] == [s,arm]]
                assert len(events) == len(published[s,arm])
                for j, line in enumerate(events):
                    k,step,won,gain,loss,keep,safe,back = map(int,line[2:])
                    assert k == j+1 and step == published[s,arm][j]
                    assert won == prev+gain-loss and keep == safe+back
                    assert 0 <= safe <= intact and keep <= min(initial,won)
                    transitions[s,arm,k].append([gain,loss,won,keep,safe,back])
                    prev,intact = won,safe
                assert prev == table[s,arm+"-500"][4]
        group = []
        for r in rows(f"{prefix}-clusters-{i}"):
            *wins, n = map(int, r)
            assert len(wins) == len(methods) and 0<=min(wins)<=max(wins)<=6 and n>0
            group.extend([wins]*n)
        assert len(group) == 600
        assert total(group) == [sum(table[s,m][4] for s in seeds) for m in methods]
        samples.append(group)
        print(prefix, "panel", i, *total(group))
    print(prefix, "historical losses / also won by A / by B", *total(lost))
    print("Compatibility historical_gain a_gain b_gain total ab hab strict-500 free-500")
    matches = defaultdict(list)
    for i in range(panels):
        for _, *flags in rows(f"{prefix}-joint-{i}"):
            o,k,e,h,a,b,ab,hab,st,fr,n = map(int, flags)
            if not e and (h or a or b):
                matches[h,a,b].append([n,n*ab,n*hab,n*st,n*fr])
    for key in sorted(matches):
        print(*key,*total(matches[key]))
    print("All target additions", *total(row for group in matches.values() for row in group))
    print("method gen100 bank entry union won kept_entry kept_old gained lost covered_additions outside_union beyond_five recovered_old")
    for m in methods:
        print(m,*total(row for s in seeds for row in stats[s,m]))
    for test, base in [(4,0),(5,0),(8,0),(11,0),(8,11)]:
        delta = [[v[test]-v[base] for v in g] for g in samples]
        print("Paired", methods[test], methods[base], *paired(delta))
    print("Exploratory arm scope accepts train_gain train_loss test_gain test_loss unchanged")
    for arm in arms:
        edits = defaultdict(list)
        for s in seeds:
            accepted = [r for r in rows("train-"+s) if r[0] == arm and r[7] == "1"]
            for k, r in enumerate(accepted, 1):
                g, l = total(transitions[s,arm,k])[:2]
                scope = "whole" if int(r[2]) == 1248 else "cell"
                edits[scope].append([1, int(r[5]), int(r[6]), g, l, int(g+l == 0)])
        for scope, changes in sorted(edits.items()):
            print(arm, scope, *total(changes))
    print("history arm published gains_losses_by_transition intact_entry returned_entry longest_lossless")
    for s in seeds:
        for arm in arms:
            progress=[]
            longest=streak=0
            for k in range(1,len(published[s,arm])+1):
                g,l,won,keep,intact,back=total(transitions[s,arm,k])
                progress.append(f"{g}/{l}")
                streak = streak+1 if g and not l else 0
                longest=max(longest,streak)
            print(s,arm,len(progress),*progress,intact,back,longest)


def games():
    batches = []
    for key in range(236200,236205):
        data=rows(f"play-{key}")
        assert [r[:2] for r in data]==[[s,m] for s in seeds for m in matched]
        values={}
        for s,m,*raw in data:
            w,d,l,n,extra=map(int,raw[:5])
            assert w+d+l == 4802 and 0<=extra<=n
            values[s,m]=[w,d,l,n,extra,float(raw[-1])]
        assert all(values[s,"separate"][:-1]==values[s,"historical"][:-1] for s in seeds)
        batches.append(values)
    print("Method games score_percent calls extras us_per_turn")
    for m in matched:
        w,d,l,n,extra,cpu=total(p[s,m] for s in seeds for p in batches)
        print(m,w+d+l,round(100*(w+d/2)/(w+d+l),4),n,extra,round(cpu/n,4))
    for s in seeds:
        print("Score",s,*(round(sum(100*(p[s,m][0]+p[s,m][1]/2) for p in batches)/24010,4) for m in matched))


if not __debug__:
    raise RuntimeError("Assertions required")
published = training()
inventory()
assess("replay", 8, published)
assess("sealed", 4, published)
games()
