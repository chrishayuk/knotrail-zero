"""Cross-check accepted steps, direct guarantees, paired intervals and match costs."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
from sys import argv
from frozen import check

if not __debug__:
    raise RuntimeError("Do not disable assertions")
out = Path(argv[1]) if len(argv) > 1 else Path("results/behaviour")
prior = Path("results/accumulate")
for study in ["achievable", "realise", "handoff", "handoff-replica", "accumulate"]:
    check(Path("results") / study / "freeze.sha256")
check(prior / "players.sha256")
if (out / "freeze.sha256").exists():
    check(out / "freeze.sha256")

seeds = "101 102 103 1 2 3".split()
shuffles = [f"random{i}" for i in range(8)]
orders = ["first", "last", *shuffles]
teams = ["team3", "team5", "team10"]
paired = [f"{parent}-{kind}" for parent in ["entry", "ab", "strict"] for kind in ["whole", "cell"]]
base = ["entry", "ab", "strict"]
methods = base + paired + orders + teams + ["archive", "prune"]


def rows(name, folder=out):
    return [line.split() for line in (folder / (name + ".txt")).read_text().splitlines()[1:]]


def sums(data):
    return [sum(column) for column in zip(*data, strict=True)]


def parent(m):
    if m in paired:
        return m.split("-")[0]
    if m in teams + ["archive"]:
        return "ab"
    return "archive" if m == "prune" else "entry"


def training():
    totals = Counter()
    order_stats = defaultdict(list)
    catalog = defaultdict(list)
    conflicts = Counter()
    coverage = Counter()
    steps = {}
    print("History differing_order_endpoints archive_delta train_gains prune_resets")
    for s in seeds:
        n, e = map(int, rows("size-"+s, prior)[0][:2])
        sources = rows("sources-"+s)
        assert len(sources) == 906
        demonstrations = Counter()
        roots = defaultdict(set)
        variants = set()
        for i, root, *kv in rows("patches-"+s):
            assert 0 <= int(root) < 128 and len(kv) % 2 == 0 and kv
            assert all(0 <= int(j) < 1248 for j in kv[::2])
            assert all(0 <= int(j) < 10 for j in kv[1::2])
            demonstrations[i] += 1
            if int(i) >= 10:
                roots["archive"].add(root)
                variants.add(tuple(kv))
            for k in [3, 5, 10]:
                if int(i) < k:
                    roots[k].add(root)
        for k,root_ids in roots.items():
            coverage[k] += len(root_ids)
        for idx, (i, family, name, *raw) in enumerate(sources):
            won, timeout, representable, proved = map(int, raw)
            assert idx == int(i) and (family == "6") == (idx < 10)
            assert 0 <= proved <= representable <= won <= 128-timeout
            assert demonstrations[i] == proved
            catalog["other" if idx < 10 else "archive"].append([128,won,timeout,representable,proved])
        for m, step, count, plan in rows("tables-"+s):
            key = s, m, int(step)
            assert key not in steps
            steps[key] = int(count), plan
        trials = defaultdict(list)
        for m, step, kind, i, checked, g, l, ok in rows("trials-"+s):
            assert int(step) == len(trials[m])+1
            g,l,ok = int(g),int(l),int(ok)
            assert ok == (l == 0 and (g > 0 or m == "prune"))
            assert g+l <= int(checked) <= n
            if m in paired + teams:
                assert int(checked) == n
            trials[m].append((int(i),kind,g,l,ok))
            if m == "archive":
                conflicts["distinct"] += 1
                conflicts["multi"] += int(i) > 1
                conflicts["gained"] += g > 0
                conflicts["lost"] += l > 0
                conflicts["positive_net"] += g > l
                conflicts["accepted"] += ok
                conflicts["multi_accepted"] += ok and int(i) > 1
        assert len(trials["archive"]) == len(variants)
        for m in methods:
            count, plan = steps[s,m,0]
            totals[m] += count
            if m in base:
                continue
            start = steps[s,parent(m),0][0]
            if m in paired:
                assert [v[0] for v in trials[m]] == list(range(7))
                assert count == start + max(g*ok for _,_,g,l,ok in trials[m])
                continue
            if m in teams:
                assert len(trials[m]) == 12
            if m in orders:
                assert sorted(x[0] for x in trials[m]) == list(range(500))
                assert all((v[0] < 7) == (v[1] == "whole") for v in trials[m])
            for j, (_,kind,g,l,ok) in enumerate(trials[m],1):
                if ok:
                    start += g
                    if m != "prune":
                        assert steps[s,m,j][0] == start
                        order_stats[m,kind].append(g)
                elif m != "prune":
                    assert (s,m,j) not in steps
            assert count == start
        assert steps[s,"entry",0][0] == e
        assert steps[s,"strict",0] == steps[s,"first",0]
        distinct = len({steps[s,m,0][1] for m in orders})
        print(s, distinct, steps[s,"archive",0][1], steps[s,"archive",0][0]-steps[s,"ab",0][0],
              sum(r[-1] for r in trials["prune"]))
    for key, values in catalog.items():
        print("Source",key,"attempts wins unresolved expressible verified",*sums(values))
    print("Training failures with at least one verified patch of 768", dict(coverage))
    print("Archive candidate counts",dict(conflicts))
    if (out / "deltas.txt").exists():
        compact = rows("deltas")
        assert [s for s, *_ in compact] == seeds
        for s, delta, digest in compact:
            assert digest == sha256((prior / f"players/{s}.zero").read_bytes()).hexdigest()
            assert delta == "v1/" + steps[s,"archive",0][1]
    print("Train method wins whole_accepts/gains cell_accepts/gains bundle_accepts/gains")
    for m in methods:
        pairs = [order_stats[m,k] for k in ["whole","cell","bundle"]]
        print(m,totals[m],*(f"{len(x)}/{sum(x)}" for x in pairs))
    return steps


def verified(steps):
    meta = rows("draws")
    assert len(meta)==4
    for i,row in enumerate(meta):
        assert list(map(int,row)) == [i,7091570+600*i,7092170+600*i]
    stats = defaultdict(list)
    order = defaultdict(list)
    for s in seeds:
        trials = {(m,int(j)):kind for m,j,kind,*rest in rows("trials-"+s)}
        for m,j,i,*values in rows("audit-"+s):
            j,i = int(j),int(i)
            assert (s,m,j) in steps and i == len(stats[s,m,j])
            r = list(map(int,values))
            w,k,g,l,history,recovered,new,composed,ga,la,old,returned,tg,tl = r
            assert w == k+g and g == recovered+new and history <= recovered
            assert composed <= g and returned <= min(old,g)
            assert min(r)>=0 and max(r)<=600
            stats[s,m,j].append(r)
        for m in methods:
            prev = stats[s,parent(m),0]
            for j in sorted([j for a,b,j in steps if a==s and b==m and j])+[0]:
                rs = stats[s,m,j]
                assert len(rs) == 4
                for i,r in enumerate(rs):
                    assert r[0] == prev[i][0]+r[-2]-r[-1]
                    assert r[0] == stats[s,"entry",0][i][0]+r[2]-r[3]
                    assert r[0] == stats[s,"ab",0][i][0]+r[8]-r[9]
                if j:
                    g,l = sums(rs)[-2:]
                    order[s,m].append((trials[m,j],g,l))
                elif order[s,m]:
                    assert sums(rs)[-2:]==[0,0]
                prev=rs
    print("Fresh method wins kept_entry gains losses past896 recovery discovery composition gain_ab loss_ab kept100 recovered100")
    for m in methods:
        print(m,*sums(r for s in seeds for r in stats[s,m,0])[:-2])
    print("Transitions method accepts longest_streak whole_g/l cell_g/l bundle_g/l")
    for m in orders+teams+["archive"]:
        longest = 0
        kinds = Counter()
        for s in seeds:
            streak = 0
            for kind,g,l in order[s,m]:
                streak = streak+1 if g and not l else 0
                longest = max(longest,streak)
                kinds[kind,0] += g
                kinds[kind,1] += l
        print(m,sum(len(order[s,m]) for s in seeds),longest,
              *(f"{kinds[k,0]}/{kinds[k,1]}" for k in ["whole","cell","bundle"]))
    print("Archive transitions with fresh changes, ordered within history")
    print("History step added_cells removed_cells training_gain fresh_gain fresh_loss")
    for s in seeds:
        wins, prev = steps[s,"ab",0][0],set()
        for j in sorted(j for a,b,j in steps if a==s and b=="archive" and j):
            now, code = steps[s,"archive",j]
            after = set() if code == "-" else set(code.split(","))
            g,l = sums(stats[s,"archive",j])[-2:]
            if g or l:
                print(s,j,",".join(sorted(after-prev)) or "-",",".join(sorted(prev-after)) or "-",now-wins,g,l)
            wins,prev = now,after
    print("By history method gained/lost vs entry and vs A+B")
    for s in seeds:
        for m in ["ab","entry-whole","entry-cell","first","last","archive"]:
            t=sums(stats[s,m,0])
            print(s,m,*t[2:4],*t[8:10])
    return stats


def intervals(stats):
    labels = (out / "clusters.txt").read_text().splitlines()[0].split()[1:-1]
    assert sorted(labels) == sorted(methods)
    groups = [[] for _ in range(4)]
    for p,*counts,n in rows("clusters"):
        v = dict(zip(labels,map(int,counts),strict=True))
        assert all(0 <= x <= 6 for x in v.values())
        v["mean-random"] = sum(v[m] for m in shuffles)/8
        groups[int(p)].extend([v]*int(n))
    for i,group in enumerate(groups):
        assert len(group) == 600
        for m in labels:
            assert sum(v[m] for v in group)==sum(stats[s,m,0][i][0] for s in seeds)
    print("Net differences and paired 95% board intervals")
    for x,y in [("entry-whole","entry-cell"),("ab-whole","ab-cell"),("strict-whole","strict-cell"),
                ("first","last"),("mean-random","first"),("mean-random","entry"),
                ("ab","entry"),("team3","ab"),("team5","ab"),("team10","ab"),("archive","ab"),
                ("prune","ab"),("archive","entry")]:
        diffs = [[v[x]-v[y] for v in group] for group in groups]
        rng=Random(237105)
        # Multinomial counts by paired difference have the same distribution
        # as resampling the boards with replacement.
        subsets = [Counter(g) for g in diffs]
        sim = [0]*4000
        for c in subsets:
            if len(c)==1:
                sim=[n+next(iter(c))*600 for n in sim]
            else:
                for i in range(4000):
                    sim[i]+=sum(rng.choices(list(c),weights=list(c.values()),k=600))
        sim.sort()
        print(x,y,sum(map(sum,diffs)),sim[100],sim[3900])


def matches():
    scores = defaultdict(list)
    for key in range(237100,237103):
        batch = rows(f"match-{key}")
        assert len(batch)==len(set((s,m) for s,m,*_ in batch))==48
        for s,m,w,d,l,calls,cpu in batch:
            n=int(w)+int(d)+int(l)
            assert n==4802 and s in seeds and m in methods
            scores[m].append([n,int(w)+int(d)/2,int(calls),float(cpu)])
    print("Method games score_percent us_per_decision")
    for m,values in scores.items():
        assert len(values)==18
        n,score,calls,cpu=sums(values)
        print(m,n,round(100*score/n,4),round(cpu/calls,4))


if __name__=="__main__":
    fitted=training()
    stats=verified(fitted)
    intervals(stats)
    matches()
