"""Read the frozen ADVERSARY ledgers without reopening any tactical boards."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
import sys

out=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/adversary")
def rows(name,skip=1):
    return [line.split() for line in (out/(name+".txt")).read_text().splitlines()[skip:]]
def total(records):
    return [sum(col) for col in zip(*records,strict=True)]
if (out/"freeze.sha256").exists():
    for line in (out/"freeze.sha256").read_text().splitlines():
        digest,path=line.split(maxsplit=1)
        f=Path(path)
        if path.endswith(("/select/mod.rs","/evaluate/general.rs")) and sha256(f.read_bytes()).hexdigest()!=digest:
            f=Path("results/early-exit/previous")/f.name
        assert sha256(f.read_bytes()).hexdigest()==digest,path
diag=defaultdict(Counter)
for panel,seed,kind,exit_at,lost,other,fixed,redirect,count in rows("diagnosis"):
    n=int(count)
    assert (int(exit_at)>0)==(kind!="outside_at_root")
    assert (exit_at==lost)==(kind=="selection")
    diag[kind].update(cases=n,other=n*int(other),fixed=n*int(fixed),local=n*int(redirect))
assert sum(a["cases"] for a in diag.values())==6872
print(dict(diag))
for kind in ["selection","earlier_exit"]:
    t=total(list(map(int,r[3:])) for r in rows("interventions") if r[2]==kind)
    assert t[:2]==[diag[kind]["cases"],diag[kind]["local"]]
    assert t[2]<=t[1]<=t[0] and t[7]<=t[6]<=t[5]<=t[4]<=t[3]
    print(kind,t)
seeds=(101,102,103,1,2,3)
methods="original start uniform cover history challenger worst value 250 500 750 replay".split()
for arm in methods[2:8]+["replay"]:
    stats=[]
    for seed in seeds:
        ledger=rows(f"{arm}-{seed}")
        assert len(ledger)==1000
        incumbent=(int(ledger[0][9]),)*2
        revision=0
        for g,r in enumerate(ledger,1):
            assert int(r[0])==g and int(r[10])*100>=95*int(r[9])
            score=(int(r[11]),int(r[10]))
            if score!=incumbent:
                assert g%50==0 and score>incumbent
                incumbent,revision=score,g
            assert int(r[12])==revision
            if g%250==0:
                path=out/"rules"/f"{seed}-{g}-{arm}.txt"
                assert path.read_text().startswith("selection-v1 ")
        stats.append(total(list(map(int,r[1:9])) for r in ledger)+list(map(int,ledger[-1][9:12]))+[int(revision!=0)])
    print(arm,total(stats))
for method in "direct one half gate copy".split():
    rr=[r for r in rows("pilot") if r[1]==method]
    w,d,l,n,k=total(list(map(int,r[2:7])) for r in rr)
    assert w+d+l==1920 and len(rr)==6
    print(method,round(100*(w+d/2)/1920,3),round(100*k/n,3),round(sum(float(r[-1])*int(r[5]) for r in rr)/n,3))
if (out/"sealed.txt").exists():
    rng=Random(1917001)
    for name in "AB":
        records=defaultdict(list)
        clusters=[]
        for panel,seed,kind,*values in rows("sealed",0):
            if panel!=name:continue
            v=list(map(int,values))
            if kind=="cluster":clusters.extend([v[:-1]]*v[-1])
            else:records[kind].append(v)
        assert len(clusters)==600 and set(records)==set(methods)
        t=total(clusters)
        for j,m in enumerate(methods):
            assert len(records[m])==6
            counts=total(records[m])
            possible,fixed,wins,old,entry,novel,viable,uniform,stable=counts
            assert t[j]==wins and max(old,entry,novel,uniform,stable)<=wins<=viable<=possible==t[12]
            if m=="replay":assert [old,entry]==t[13:]
            print(name,m,counts)
        draws=[total(rng.choices(clusters,k=600)) for _ in range(4000)]
        for m in (1,2,3,5,6,7):
            gain=sorted(v[11]-v[m] for v in draws)
            print(name,"replay minus",methods[m],gain[100],gain[3900])
print("Audit passed")
