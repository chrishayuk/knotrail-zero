"""Check CONTINUE ledgers without reopening any tactical positions."""
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random

out = Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/continue")
seeds = (101,102,103,1,2,3)
methods = "original start 250 500 750 middle random reverse flat clear value".split()
def rows(name,skip=1):
    for row in (out/(name+".txt")).read_text().splitlines()[skip:]:
        yield row.split()
def totals(records):
    return [sum(c) for c in zip(*records)]
if (out/"freeze.sha256").exists():
    for line in (out/"freeze.sha256").read_text().splitlines():
        digest,path=line.split(maxsplit=1)
        f=Path(path)
        if f.as_posix().endswith("/continuation/mod.rs") and sha256(f.read_bytes()).hexdigest()!=digest:
            f=Path("results/adversary/previous/mod.rs")
        elif '/specialise/select/' in path and sha256(f.read_bytes()).hexdigest()!=digest:
            f=Path("results/early-exit/previous")/f.name
        assert sha256(f.read_bytes()).hexdigest()==digest,path

for arm in ("random","middle","reverse"):
    records=[]
    for s in seeds:
        log=list(rows(f"train-{arm}-{s}"))
        assert len(log)==1000
        best=(int(log[0][9]),)*2
        revision=0
        for g,row in enumerate(log,1):
            assert int(row[0])==g and int(row[4])==384
            assert int(row[10])*100>=95*int(row[9])
            score=int(row[11]),int(row[10])
            if score!=best:
                assert score>best and g%50==0
                best,revision=score,g
            assert revision==int(row[12])
            if g%250==0:
                rule=(out/f"rules/{arm}-{s}-{g}.txt").read_text().splitlines()
                tag,width,gain=rule[0].split()
                assert tag=="continue-v1" and float(gain)==float(row[-1]) and len(rule)==8
                assert all(len(h.split())==3*int(width)+160 for h in rule[1:])
        records.append([*map(int,log[-1][9:12]),*totals([list(map(int,row[1:7])) for row in log])])
    print(arm,"protected kept total restarts distance examples plies selector fixed",totals(records))
curve=list(rows("curve"))
for n in (0,1,4,8,16,32,100):
    sample=[r for r in curve if int(r[1])==n]
    assert sorted(int(r[0]) for r in sample)==sorted(seeds)
    assert all(sum(map(int,r[2:5]))==320 for r in sample)
    w,d,l,c,k=totals(list(map(int,r[2:7])) for r in sample)
    print("guided",n,w,d,l,round(100*(w+d/2)/1920,3),round(sum(float(r[7])*int(r[5]) for r in sample)/c,3),round(k/c,3))
if (out/"failures.txt").exists():
    failures=defaultdict(Counter)
    for pop,s,depth,n,changed,agreed in rows("failures"):
        failures[int(depth)].update(lost=int(n),changed=int(changed),agreed=int(agreed))
    print("losses by first failing decision",sorted(failures.items()))
    assert sum(c["lost"] for c in failures.values())==827 and failures[1]["lost"]==205
    assert sum(c["agreed"] for c in failures.values())==422

rng=Random(1839001)
def interval(samples):
    v=sorted(samples)
    return v[len(v)//40],v[len(v)*39//40]
if (out/"sealed.txt").exists():
    for panel in "AB":
        groups=defaultdict(list)
        clusters=[]
        for p,s,kind,*counts in rows("sealed",0):
            if p!=panel:continue
            v=list(map(int,counts))
            if kind=="cluster":
                clusters.extend([v[:-1]]*v[-1])
            else:
                assert kind in methods and len(v)==9
                groups[kind].append(v)
        assert len(clusters)==600
        t=totals(clusters)
        for i,m in enumerate(methods):
            assert len(groups[m])==6
            data=totals(groups[m])
            free,fixed,win,old,start,outside,viable,both,continuous=data
            assert t[i]==win and t[11]==free and win<=viable<=free and fixed<=free
            assert max(old,start,both,continuous,outside)<=win
            if m=="middle":assert t[12:]==[old,start]
            print(panel,m,data)
        draws=[totals(rng.choices(clusters,k=600)) for _ in range(4000)]
        print(panel,"realised retained start-retained",t[5]/t[11],t[12]/t[0],t[13]/t[1])
        print(panel,"paired gain 95%",{methods[i]:interval(r[5]-r[i] for r in draws) for i in (1,6,7,8,9,10)})
print("Audit passed")
