"""Verify the distinct frozen sixth policy trials and summarise by board."""
from pathlib import Path
from collections import defaultdict
from random import Random
from sys import argv
from frozen import check

out=Path(argv[1]) if len(argv)>1 else Path("results/realise")
check(Path("results/achievable/freeze.sha256"))
check(out/"freeze.sha256")
seeds="101 102 103 1 2 3".split()
columns=["ordinary","complement","random"]
methods=["entry"]+columns+[c+"_raw" for c in columns]


def rows(name):
    return [line.split() for line in (out/(name+".txt")).read_text().splitlines()[1:]]


def total(series):
    return [sum(t) for t in zip(*series,strict=True)]


def teaching():
    samples=defaultdict(list)
    calibration=defaultdict(list)
    for s in seeds:
        outcomes=rows("learn-"+s)
        assert len(outcomes)==75
        for i,(g,name,*data) in enumerate(outcomes):
            assert int(g)==50*(i//3+1) and name==columns[i%3]
            v=list(map(int,data))
            assert len(v)==5 and 0<=sum(v[1:])<=v[0]<=3200
            samples[name,int(g)<=1000].append(v)
        limits=rows("threshold-"+s)
        assert [r[0] for r in limits]==columns
        for label,n,base,gain,loss,margin in limits:
            assert 0<=100*int(loss)<=int(base)<=int(n) and int(gain)>=int(loss)
            path=out/f"rules/{s}-1000-{label}.txt"
            assert float(path.read_text().split()[1])==float(margin)
            calibration[label].append(list(map(int,[n,base,gain,loss])))
    print("Method eligible unknown entry_only extra_only both | calibration total protected gained lost")
    for name in columns:
        print(name,*total(samples[name,True]),"|",*total(calibration[name]))


def panels():
    draws=rows("draws")
    assert len(draws)==4 and len(set((out/"streams.txt").read_text().split()))==4
    totals=defaultdict(list)
    populations=[]
    for i,(panel,start,end) in enumerate(draws):
        assert i==int(panel) and int(start)+600==int(end)
        if i:
            assert start==draws[i-1][2]
        block=rows("panel-"+panel)
        assert [r[:2] for r in block]==[[s,m] for s in seeds for m in methods]
        here=defaultdict(list)
        for s,m,*data in block:
            bank,extra,old,win,held,gain,lost,new,first=map(int,data)
            assert 0<=held<=min(win,old) and win-held==gain and old-held==lost
            assert old<=bank<=extra<=600 and 0<=new<=gain and win<=extra and 0<=first<=600
            if m=="entry":
                assert win==old and not new+first and bank==extra
            here[m].append(list(map(int,data)))
            totals[m].append(list(map(int,data)))
        for j in range(6):
            assert len({(here[m][j][0],here[m][j][2]) for m in methods})==1
            for m in columns:
                assert here[m][j][1]==here[m+"_raw"][j][1]
        boards=[]
        for line in rows("clusters-"+panel):
            *x,n=map(int,line)
            assert min(x)>=0 and max(x)<=6 and n>0
            boards.extend([x]*n)
        assert len(boards)==600
        assert total(boards)==[total(here[m])[3] for m in methods]+[total(here[m])[7] for m in methods[1:]]
        populations.append(boards)
        print("Panel",i,*total(here["complement"]))
    print("Method bank expanded entry won held gained lost beyond_bank sixth_first")
    for m in methods:
        print(m,*total(totals[m]))
    for j,s in enumerate(seeds):
        print("Complementary",s,*total(totals["complement"][j::6]))
    for j,k in [(2,0),(2,1),(2,3),(5,0),(5,4),(5,6)]:
        delta=[[r[j]-r[k] for r in pop] for pop in populations]
        rng=Random(233031)
        rep=sorted(sum(sum(rng.choices(d,k=len(d))) for d in delta) for _ in range(4000))
        print("Paired total",methods[j],methods[k],sum(map(sum,delta)),rep[100],rep[3900])


def matches():
    whole=defaultdict(list)
    for key in range(233010,233015):
        raw=rows(f"play-{key}")
        assert [r[:2] for r in raw]==[[s,m] for s in seeds for m in methods]
        for s,m,*data in raw:
            w,d,l,calls,k=map(int,data[:5])
            assert w+d+l==4802 and calls>=k and (m!="entry" or k==0)
            whole[m].append([w,d,l,calls,k,float(data[5])])
    print("Method games score% decisions sixth cpu_us_per_decision")
    for m in methods:
        w,d,l,calls,k,t=total(whole[m])
        print(m,w+d+l,round(100*(w+d/2)/(w+d+l),4),calls,k,round(t/calls,4))


teaching()
panels()
matches()
