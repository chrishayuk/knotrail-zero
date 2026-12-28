"""Check matched partitions and reconstruct identity-level results from frozen ledgers."""
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
import sqlite3
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/capability")
db=sqlite3.connect((root/"capabilities.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)


def rows(name, folder=root):
    with (folder/(name+".txt")).open() as f:
        next(f)
        for line in f:
            yield line.split()


def check_controls(s):
    counts=defaultdict(Counter)
    for g,i,j,*_ in rows(f"sets-{s}"):
        assert int(j)==counts[g][i]
        counts[g][i]+=1
    costs={}
    maps={}
    for g,m,idx in rows(f"membership-{s}"):
        parts=[list(map(int,r.split(","))) for r in idx.split("/")]
        flat=[x for a in parts for x in a]
        assert sorted(flat)==list(range(sum(counts[g].values())))
        assert [len(a) for a in parts]==([1]*len(flat) if "flat" in m else list(counts[g].values()))
        if "shuffle" in m:
            assert flat!=sorted(flat)
        else:
            assert flat==sorted(flat)
        maps[g,m]=idx
    for g,m,f,n,k,obs,r,full,w,multi,terms,pin in rows(f"trials-{s}"):
        assert len(pin)==64 and int(obs)==sum(counts[g].values()) and len(counts[g])==int(n)
        assert sum(v>1 for v in counts[g].values())==int(k)
        if m not in ("sleep","reference","base"):
            assert (g,m) in maps
            cost=(obs,terms)
            assert costs.setdefault((g,m.startswith("grow")),cost)==cost
        if g=="100":
            assert db.execute("SELECT sum(agreed),sum(agreed=members),sum(guarantee='W') FROM outcome WHERE seed=? AND method=?",(s,m)).fetchone()==(int(r),int(full),int(w))
    assert len(maps)==90 and len(counts)==17
    for g in counts:
        assert maps[g,"growshuffle"]==maps[g,"shuffle1"]
        assert maps[g,"grow"]==maps[g,"joint"]
    for row in rows(f"publish-{s}"):
        assert 10*int(row[5])>=9*int(row[4])
        assert int(row[8])<=2*(int(costs["100",False][1])+88)


def witness(a,b,line):
    for i,d in enumerate(line):
        x=int(d)-1
        assert 0<=x<7
        bit=next(1<<(8*y+x) for y in range(6) if (a|b)&(1<<(8*y+x))==0)
        a,b=b,a|bit
        win=any(b & b>>k & b>>(2*k) & b>>(3*k) for k in (1,7,8,9))
        assert i==len(line)-1 or not win
    assert (win and len(line)%2==0) or (not win and (a|b).bit_count()==42)


def check_proofs():
    boards={(p,str(i)):(x,y) for p,i,x,y in db.execute("SELECT * FROM exam")}
    assert len(boards)==1800
    for prefix,size in [("",352800),("more-",32400)]:
        count=0
        for row in rows(prefix+"proof"):
            p,i,z,n,line=row[-5:]
            assert 0<int(n)<=5_000_000
            if z=="W":
                assert line=="-"
            else:
                assert z=="F"
                witness(*boards[p,i],line)
            count+=1
        assert count==size
    for prior,now in [("first","reference"),("control","sleep")]:
        step="100" if now=="reference" else "500"
        earlier={(int(s),p,int(i)) for s,g,m,p,i,z,n,w in rows("proof", Path("results/repair")) if g==step and m==prior and z=="W"}
        assert earlier==wins((101,102,103),int(step),now,"AB")


def wins(seeds,g,m,panels):
    return {(s,p,i) for s,p,i in db.execute("SELECT seed,panel,position FROM verified WHERE method=? AND step=?",(m,g)) if s in seeds and p in panels}


def report(seeds):
    print("Cohort",seeds)
    scores=defaultdict(list)
    for s,g,m,k,w,d,l,cpu in rows("matches"):
        if int(s) in seeds:
            assert int(w)+int(d)+int(l)==4802
            scores[int(g),m].append((int(w)+0.5*int(d))/48.02)
    for panels in ("AB","CD","EF","CDEF"):
        reference=wins(seeds,100,"reference",panels)
        print(panels,"reference",len(reference))
        for (g,m),values in scores.items():
            if g==0 or (g==100 and "E" in panels) or (g==500 and m in ("single","base") and "E" in panels):
                continue
            now=wins(seeds,g,m,panels)
            assert len(values)==6
            print(g,m,len(now),len(reference&now),len(now-reference),round(mean(values),3))
        route=wins(seeds,500,"route",panels)
        print("route by seed (reference, kept, acquired)",[(len(a),len(a&b),len(b-a)) for s in seeds
              for a,b in [(wins([s],100,"reference",panels),wins([s],500,"route",panels))]])
        if panels=="AB":
            ts=[wins(seeds,g,"route",panels) for g in (200,300,400,500)]
            print("checkpoints",[(len(x),len(x&reference)) for x in ts],"continuous",len(reference.intersection(*ts)))
    streams=defaultdict(list)
    for s,m,plies,k,w,d,l in rows("repeat"):
        if int(s) in seeds:
            assert int(w)+int(d)+int(l)==4802
            streams[m,plies].append((int(w)+0.5*int(d))/48.02)
    for (m,plies),values in streams.items():
        assert len(values)==(15 if plies=="4" else 6)
        print(m,plies,round(mean(values),3))
    where=" WHERE seed IN (?,?,?)"
    for query in ["SELECT method,count(*),sum(agreed),sum(agreed=members),sum(guarantee='W'),sum(guarantee='W' AND members>1) FROM outcome"+where+" GROUP BY method",
                  "SELECT operation,count(*) FROM interference"+where+" GROUP BY operation",
                  "SELECT operation,count(*),sum(opposing>0) FROM overlap"+where+" GROUP BY operation",
                  "SELECT method,count(*) FROM collateral"+where+" AND method='joint' GROUP BY method"]:
        print(*db.execute(query,seeds).fetchall())


for seeds in [(101,102,103),(1,2,3)]:
    for seed in seeds:
        check_controls(seed)
    report(seeds)
check_proofs()
print("All checks passed")
