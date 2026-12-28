"""Check shared slots at every turn. Resample opponent streams as units."""
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean
from sys import argv
from frozen import check

root=Path(argv[1]) if len(argv)>1 else Path("results/rollout-budget")
if (root/"freeze.sha256").exists():
    check(root/"freeze.sha256")
check(Path("results/achievable/freeze.sha256"))
names=["random","prior","uncertain"]
histories=[101,102,103,1,2,3]
rates=[6,3,2]
keys=range(232301,232311)
matches=defaultdict(list)


def rows(file):
    return (l.split() for l in (root/file).read_text().splitlines()[1:])


def score(data):
    wins,draws,losses,*_=map(sum,zip(*data,strict=True))
    return 100*(wins+draws/2)/(wins+draws+losses)


for k in keys:
    turns=defaultdict(int)
    slots=defaultdict(int)
    for line in rows(f"slots-{k}.txt"):
        s,d,t,r,p,u,n=map(int,line)
        assert min(r,p,u)//d==n and t==turns[s,d] and t<=18
        assert 0<=n and max(r,p,u)<=4802
        turns[s,d]+=1
        slots[s,d]+=n
    assert len(turns)==18
    wanted={(s,d,m) for s in histories for d in rates for m in names}
    for seed,denom,name,*data in rows(f"budget-{k}.txt"):
        s,d=int(seed),int(denom)
        wanted.remove((s,d,name))
        w,t,l,c,paid,plies,used=map(int,data[:-1])
        assert w+t+l==4802 and paid==slots[s,d] and 0<=used<=paid<=min(plies,c)
        matches[d,name].append((w,t,l,c,paid,plies,used,float(data[-1])))
    assert not wanted

for d in rates:
    print("One in",d,"games score% calls rollouts simulated_plies switches us_per_decision")
    for name in names:
        a=matches[d,name]
        w,t,l,c,n,p,u,cpu=map(sum,zip(*a,strict=True))
        print(name,w+t+l,round(score(a),4),c,n,p,u,round(cpu/c,4))
    for control in names[:2]:
        a,b=matches[d,"uncertain"],matches[d,control]
        paired=[score(a[i:i+6])-score(b[i:i+6]) for i in range(0,len(a),6)]
        rng=Random(232311)
        bootstrap=sorted(mean(rng.choices(paired,k=len(paired))) for _ in range(10000))
        print("Uncertain minus",control,"pp and 95% stream interval",
              *(round(x,4) for x in (mean(paired),bootstrap[250],bootstrap[9750])),
              "positive streams",sum(x>0 for x in paired))
        print("By history pp",*(round(score(a[j::6])-score(b[j::6]),4) for j in range(6)))
