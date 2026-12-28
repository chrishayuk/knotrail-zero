"""Identity checks and paired board uncertainty for the sixth-column handoff."""
from collections import defaultdict
from pathlib import Path
from random import Random
from sys import argv, float_info
from frozen import check

out=Path(argv[1]) if len(argv)>1 else Path("results/handoff")
for p in [Path("results/achievable"),Path("results/realise"),out]:
    check(p/"freeze.sha256")
seeds="101 102 103 1 2 3".split()
methods="entry opening once repeat held history history_once".split()


def rows(name,p=out):
    return [line.split() for line in (p/(name+".txt")).read_text().splitlines()[1:]]


def total(seq):
    return [sum(c) for c in zip(*seq,strict=True)]


def calibration():
    comparison=defaultdict(list)
    for s in seeds:
        local=rows("threshold-"+s,Path("results/realise"))[1]
        method,n,prior,gain,loss,threshold=local
        assert method=="complement"
        n,prior,gain,loss=map(int,[n,prior,gain,loss])
        comparison["local"].append([n,prior,gain,loss,0])
        selected=rows("selected-"+s)
        assert [q[0] for q in selected]==methods[4:]
        for scope,cut in selected:
            candidates=[r for r in rows("trials-"+s) if r[0]==scope]
            size,baseline=map(int,candidates[0][1:3])
            best=baseline,baseline
            best_t=float_info.max
            unknown=0
            for _,count,original,t,won,kept,censored in candidates:
                t=float(t)
                w,k,c=map(int,[won,kept,censored])
                assert int(count)==size and int(original)==baseline
                assert k<=baseline<=size and 0<=k<=w<=size-c
                if scope=="held" and t==float(threshold):
                    assert (size,baseline)==(n,prior)
                    comparison["repeat"].append([size,baseline,w-k,baseline-k,c])
                if k*100>=baseline*99 and (w,k)>best:
                    best=(w,k)
                    best_t=t
                    unknown=c
            assert best_t==float(cut)
            w,k=best
            comparison[scope].append([size,baseline,w-k,baseline-k,unknown])
    print("Calibration scope boards starting gained lost inconclusive")
    for scope,data in comparison.items():
        assert len(data)==6
        print(scope,*total(data))


def panels():
    totals=defaultdict(list)
    transitions=defaultdict(int)
    groups=[]
    draws=rows("draws")
    assert len(draws)==4 and len(set((out/"streams.txt").read_text().split()))==4
    for i,(panel,start,end) in enumerate(draws):
        assert int(panel)==i and int(end)-int(start)==600
        if i:
            assert draws[i-1][2]==start
        data=rows(f"panel-{i}")
        assert [r[:2] for r in data]==[[s,m] for s in seeds for m in methods]
        here=defaultdict(list)
        for s,m,*v in data:
            small,full,old,entry,win,original,kept,gain,loss,added,first=map(int,v)
            assert 0<=original<=min(old,win) and 0<=kept<=min(entry,win)
            assert max(entry,old)<=small<=full<=600 and win<=full and first<=600
            assert win-kept==gain and entry-kept==loss and added<=gain
            if m=="entry":
                assert win==kept==entry and not added+first
            here[m].append(list(map(int,v)))
            totals[m].append(list(map(int,v)))
        counts=defaultdict(list)
        for s,*v in rows(f"transition-{i}"):
            switch,base,opening,once,repeat,n=map(int,v)
            assert n>0 and all(x in [0,1] for x in [switch,base,opening,once,repeat])
            assert (opening==once if switch else base==opening)
            counts[s].append([n,switch*n,base*n,opening*n,once*n,repeat*n])
            transitions[base,opening,once,repeat]+=n
        for j,s in enumerate(seeds):
            assert len({tuple(here[m][j][:4]) for m in methods})==1
            z=total(counts[s])
            assert z[0]==600 and all(z[1]==here[m][j][-1] for m in methods[1:4])
            assert z[2:]==[here[m][j][4] for m in methods[:4]]
        population=[]
        for line in rows(f"clusters-{i}"):
            *a,n=map(int,line)
            assert min(a)>=0 and max(a)<=6 and n>0
            population.extend([a]*n)
        assert len(population)==600 and total(population)==[total(here[m])[4] for m in methods]
        groups.append(population)
        print("Panel",i,"wins",*total(population))
    print("Method available_five available_six original entry won retained_original held_entry gained lost beyond_five switched_first")
    for m in methods:
        print(m,*total(totals[m]))
    for j,s in enumerate(seeds):
        print(s,"wins",*(total(totals[m][j::6])[4] for m in methods))
    print("Same position and gate, permissions added")
    for j in range(3):
        acquired=sum(n for y,n in transitions.items() if y[j]<y[j+1])
        lost=sum(n for y,n in transitions.items() if y[j]>y[j+1])
        print(methods[j],"to",methods[j+1],"gained",acquired,"lost",lost)
    print("Among original entry losses by repeat, opening failed / opening passed but once failed / both passed")
    print(*[sum(n for (b,r,o,t),n in transitions.items()
                if b and not t and (0 if not r else 1 if not o else 2)==i) for i in range(3)])
    for j,k in [(1,0),(2,1),(3,2),(4,3),(4,0),(5,0),(6,0)]:
        delta=[[y[j]-y[k] for y in group] for group in groups]
        rng=Random(234015)
        q=sorted(sum(sum(rng.choices(g,k=600)) for g in delta) for _ in range(4000))
        print("Paired",methods[j],methods[k],sum(map(sum,delta)),q[100],q[3900])


def games():
    records=defaultdict(list)
    for key in range(234010,234015):
        games=rows(f"play-{key}")
        assert [r[:2] for r in games]==[[s,m] for s in seeds for m in methods]
        for s,m,*data in games:
            w,d,l,calls,switches=map(int,data[:5])
            assert w+d+l==4802 and 0<=switches<=calls
            if m in ("opening","once","history_once"):
                assert switches<=4802
            records[m].append([w,d,l,calls,switches,float(data[5])])
    print("Method games score% decisions sixth cpu_us_per_decision")
    for name in methods:
        w,d,l,calls,k,t=total(records[name])
        print(name,w+d+l,round(100*(w+d/2)/(w+d+l),4),calls,k,round(t/calls,4))


calibration()
panels()
games()
