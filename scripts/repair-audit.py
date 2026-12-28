"""Recompute the repair comparisons and replay every recorded losing line."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
import sys

out = Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/repair")
seeds = ("101","102","103")
methods = "control uniform first quarter qualified learned trigger".split()


def rows(name):
    return [r.split() for r in (out/(name+".txt")).read_text().splitlines()[1:]]


def canonical(a,b):
    def flip(z):
        return sum(1<<(8*y+6-x) for y in range(6) for x in range(7) if z & (1<<(8*y+x)))
    return min((a,b),(flip(a),flip(b)))


def witness(a,b,line):
    path=[]
    for j,move in enumerate(line):
        x=int(move)-1
        assert 0<=x<7
        if j%2==0:
            path.append((a,b))
        bit=next(1<<(8*y+x) for y in range(6) if not (a|b)&(1<<(8*y+x)))
        a,b=b,a|bit
        won=any(b & (b>>k) & (b>>(2*k)) & (b>>(3*k)) for k in (1,7,8,9))
        assert not won or j==len(line)-1
    assert (won and len(line)%2==0) or (not won and (a|b).bit_count()==42)
    return path


def diagnostics():
    delays=Counter()
    sizes=Counter()
    local=Counter()
    fragile=Counter()
    trials=0
    extended=Counter()
    for seed in seeds:
        cases=[r for r in rows("cases-"+seed) if r[7]!="-"]
        diag=rows("diagnostic-"+seed)
        branches=rows("branches-"+seed)
        assert len(cases)==len(diag)==len(branches)
        deeper=rows("extended-"+seed)
        assert [x[:2] for x in deeper]==[x[:2] for x in branches if x[3]=="0"]
        for a,b,n,k,patch in deeper:
            assert int(n)<=100000
            if k!="0":
                assert len(set(patch.split("/")))==int(k)
            extended[int(k)]+=1
        for c,d,b in zip(cases,diag,branches):
            assert c[:2]==d[:2]==b[:2] and c[7]==d[2]
            path=witness(int(c[0]),int(c[1]),c[6])
            assert int(c[7])<len(path) and int(d[-1])<len(path)
            local[c[10]]+=1
            size=int(b[3])
            sizes[size]+=1
            trials+=int(b[2])
            if size:
                patches=[tuple(map(int,s.split(","))) for s in b[6].split("/")]
                assert len(set(patches))==len(patches)==size
                assert tuple(map(int,b[4:6])) in patches
                assert c[10]!="none" or any(s not in path for s in patches)
            else:
                assert tuple(map(int,b[4:6]))==path[int(c[7])]
            if d[3]!="-":
                assert int(d[3])>=int(c[7])
                delays[int(d[3])-int(c[7])]+=1
                if c[9]!="-":
                    fragile[int(c[9])-int(d[3])]+=1
    print("Delay from divergence to actual loss",delays,"fragility vs loss",fragile)
    print("Extended after freeze",extended)
    print("Witness-only",local,"branch sizes (0 unresolved)",sizes,"trials",trials)
    for method in methods:
        data=[r for s in seeds for r in rows(f"long-{s}-{method}")]
        assert [int(r[0]) for r in data]==list(range(100,501,25))*3
        for r in data:
            assert int(r[5]) in (0,320) and int(r[6]) in (0,25,50,100)
            if r[6]=="0":
                assert r[7:10]==["0","0","0"]
            if method in ("qualified","trigger") and int(r[6]):
                assert int(r[8])>int(r[7]) and int(r[8])>=4*int(r[7])
        print(method,"probes",sum(int(r[5]) for r in data),"published",Counter(r[6] for r in data),
              "gate lost / added",*[sum(int(r[i]) for r in data) for i in (7,8)])


def endpoint():
    roots={(p,i):(int(a),int(b)) for p,i,a,b in rows("roots")}
    assert len(roots)==len({canonical(*s) for s in roots.values()})==600
    scores=defaultdict(dict)
    for s,g,m,k,w,d,l in rows("matches"):
        assert int(w)+int(d)+int(l)==4802
        scores[int(g),m][s,k]=(int(w)+int(d)/2)/48.02
    victories=defaultdict(set)
    complete=defaultdict(set)
    for s,g,m,p,i,z,n,line in rows("proof"):
        key=int(g),m
        assert (s,p,i) not in complete[key]
        complete[key].add((s,p,i))
        assert 0<int(n)<=5000000
        if z=="F":
            witness(*roots[p,i],line)
        else:
            assert z=="W" and line=="-"
            victories[key].add((s,p,i))
    assert scores.keys()==complete.keys() and len(complete)==42
    assert all(len(v)==1800 for v in complete.values())
    assert all(len(v)==6 for v in scores.values())
    start=victories[0,"start"]
    base=victories[100,"control"]
    print("step method W panels seeds lost added orig_kept later_kept score% per_seed")
    for (g,m),v in victories.items():
        if g not in (0,100,500):
            continue
        sc=scores[g,m]
        per_seed=[mean(x for (s,_),x in sc.items() if s==seed) for seed in seeds]
        print(g,m,len(v),*[sum(t[1]==p for t in v) for p in "AB"],*[sum(t[0]==s for t in v) for s in seeds],
              len(base-v),len(v-base),len(v&start),len(v&(base-start)),round(mean(sc.values()),3),
              *[round(x,2) for x in per_seed])
    for method in methods:
        series=[victories[g,method] for g in range(100,501,100)]
        print(method,"W by step",*[len(x) for x in series],"held throughout",len(set.intersection(*series)),
              "step 100 surviving to 500",len(series[0]&series[-1]),
              "direct",*[round(mean(scores[g,method].values()),2) for g in range(100,501,100)])
    recovered=victories[100,"first"]-base
    print("Step 100 first recovered",len(recovered&start),"novel",len(recovered-start),
          "additions surviving to 500",len(recovered&victories[500,"first"]))
    print("Step 100 first and solver shared",len(victories[100,"first"]&victories[100,"solver"]))
    print("Step 500 first vs control",len(victories[500,"first"]-victories[500,"control"]),
          "added",len(victories[500,"control"]-victories[500,"first"]),"lost")


if __name__=="__main__":
    diagnostics()
    endpoint()
