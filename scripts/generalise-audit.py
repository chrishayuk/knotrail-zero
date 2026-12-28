"""Validate the aggregate ledgers and compute board-clustered intervals."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
import sys

out = Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/generalise")
prev = Path("results/select")
seeds = [101,102,103,1,2,3]

def totals(rows):
    return [sum(col) for col in zip(*rows)]

def read(name):
    return [line.split() for line in (out/(name+".txt")).read_text().splitlines()[1:]]

if (out/"freeze.sha256").exists():
    for row in (out/"freeze.sha256").read_text().splitlines():
        digest,path=row.split(maxsplit=1)
        f=Path(path)
        if sha256(f.read_bytes()).hexdigest()!=digest and '/specialise/select/' in path:
            f=Path("results/continue/previous")/f.name
        assert sha256(f.read_bytes()).hexdigest()==digest,path
overlap=[list(map(int,r[2:])) for r in read("overlap")]
assert len(overlap)==12 and totals(overlap)==[1,0]
print("training probes on exposed panels, historical and previous",totals(overlap))
rules=list((prev/"rules").glob("*.txt"))
assert len(rules)==480
for f in rules:
    assert f.read_bytes()==(out/"rules"/f.name).read_bytes()
budgets=[]
protected=[]
for s in seeds:
    for kind in ["study","gates","evidence"]:
        p=f"{kind}-{s}.txt"
        assert (out/p).read_bytes().startswith((prev/p).read_bytes())
    data=read(f"study-{s}")
    budget=read(f"budget-{s}")
    effort=read(f"evidence-{s}")
    assert len(data)==len(budget)==len(effort)==1000
    protected.append([int(data[-1][10]),int(data[-1][11])])
    for i,(r,v,e) in enumerate(zip(data,budget,effort),1):
        assert int(r[0])==i==int(v[0])==int(e[0])
        assert v[1]==v[3]==e[2] and v[2]==e[4]
        assert int(r[11])*100>=95*int(r[10])
        budgets.append(list(map(int,v[1:])))
print("protected, retained",totals(protected))
print("matched budget",totals(budgets))
print("compression",totals([list(map(int,r[:4]+r[5:])) for s in seeds for r in read(f"fit-{s}")]))
for m in ["500","1000","skip","small"]:
    games=[(list(map(int,r[2:7])),float(r[7])) for r in read("games") if r[1]==m]
    w,d,l,n,k=totals(v for v,t in games)
    assert w+d+l==28812 and len(games)==6
    print(m,round(100*(w+d/2)/28812,3),round(sum(t*v[3] for v,t in games)/n,3),round(k/n,4))

data=defaultdict(lambda:defaultdict(list))
for ledger in ["panels","sealed"]:
    if not (out/(ledger+".txt")).is_file():
        continue
    for line in (out/(ledger+".txt")).read_text().splitlines():
        panel,seed,kind,*counts=line.split()
        data[panel][kind].append(list(map(int,counts)))
clusters={}
methods="old now 250 500 750 1000 random priority skip small".split()
for name,r in data.items():
    t={k:totals(v) for k,v in r.items()}
    print(name,"totals",*(t[m][3] for m in methods))
    for m in methods:
        assert len(r[m])==6
        base,whole,free,wins,kept,common,novel,agree,first,held=t[m]
        assert kept<=min(wins,base) and common<=min(wins,t["500"][3])
        assert m=="small" or wins<=first<=free
        assert whole<=free
    for m in ["500","1000","skip","small"]:
        print(name,m,t[m])
    print("strata",*[t[k] for k in ["agreement","four_one","three","split"]])
    print("proof",*[t[k] for k in ["proof1","proof17","proof65","proof513"]])
    print("bound",t["votes"],t["features"])
    assert sum(t[k][0] for k in ["agreement","four_one","three","split"])==free
    assert sum(t[k][0] for k in ["proof1","proof17","proof65","proof513"])==base
    if name=="self":
        continue
    rows=[row[:-1] for row in r["cluster"] for _ in range(row[-1])]
    assert len(rows)==600 and totals(rows)==[base,t["500"][3],t["1000"][3],free,t["1000"][4]]
    clusters[name]=rows
assert [totals(clusters[k])[:2] for k in ["historical","previous"]]==[[146,145],[182,214]]

# Resample boards, preserving all paired histories. Independent draws for
# the two streams. Intervals condition on the six frozen training histories.
rng=Random(1755004)
def sample(panel):
    return totals(rng.choices(clusters[panel],k=600))
def interval(v):
    v.sort()
    return round(v[len(v)//40],4),round(v[len(v)*39//40],4)
def rates(v):
    return v[1]/v[3],v[2]-v[1],v[2]/v[3],v[4]/v[0]
diffs=[]
for _ in range(4000):
    a,b=sample('historical'),sample('previous')
    diffs.append([b[1]-a[1],rates(b)[0]-rates(a)[0],(b[1]-b[0])-(a[1]-a[0])])
print("prior gaps 95%",[interval(list(v)) for v in zip(*diffs)])
if "sealed" in clusters:
    draws=[rates(sample('sealed')) for _ in range(4000)]
    print("sealed 95%",[interval(list(v)) for v in zip(*draws)])
def pool(names):
    for key in methods+["agreement","four_one","three","split","features","votes","proof1","proof17","proof65","proof513"]:
        print(key,totals(row for name in names for row in data[name][key]))
if all("repeat"+str(i) in data for i in (1,2,3)):
    print("Three replications")
    repeats=["repeat1","repeat2","repeat3"]
    pool(repeats)
    rng.seed(1755005)
    draws=[rates(totals(sample(k) for k in repeats)) for _ in range(4000)]
    print("replications 95%",[interval(list(v)) for v in zip(*draws)])
if "sealed" in data:
    print("All new independent tactical samples")
    pool(["repeat1","repeat2","repeat3","sealed"])
print("Audit passed")
