"""Check frozen ledgers with the standard library. No solver, game engine or model files."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
import sys

root = Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/consolidate")
seeds = ("1","2","3")
active = ("C3","C4","C5","C6")
sleep = ("S3","S4","S5","S6","S7")
def rows(name):
    return [line.split() for line in (root / (name+".txt")).read_text().splitlines()[1:]]


def witness(state, path):
    a,b = state
    for i,c in enumerate(path):
        x = int(c)-1
        assert 0 <= x < 7
        bit = next(1 << (y*8+x) for y in range(6) if not (a|b) & (1 << (y*8+x)))
        a,b = b,a|bit
        won = any(b & (b>>d) & (b>>(2*d)) & (b>>(3*d)) for d in (1,7,8,9))
        assert not won or i == len(path)-1
    assert (won and len(path)%2 == 0) or (not won and (a|b).bit_count()==42)


def check_training():
    points = Counter()
    screen = rows("screen")
    assert {(a,s) for a,s,*_ in screen} == {(a,s) for a in active+sleep for s in seeds}
    assert len(screen)==27
    for a,_,w,d,l in screen:
        assert int(w)+int(d)+int(l)==1000
        points[a]+=2*int(w)+int(d)
    extend = ("C2",max(active,key=points.get),max(sleep,key=points.get))
    assert ",".join(extend)==(root/"extend.txt").read_text().strip()
    for end,arms in [(100,("C2",)+active+sleep),(500,extend)]:
        for a in arms:
            data = [rows(f"{a}-{s}-{end}") for s in seeds]
            for seed,run in zip(seeds,data):
                assert len(run)==end
                if end==500:
                    assert [r[:9] for r in run[:100]]==[r[:9] for r in rows(f"{a}-{seed}-100")]
                waiting = 0
                for g,r in enumerate(run,1):
                    assert int(r[0])==g and len(r[11])==64
                    assert a=="S6" or int(r[3])==0
                    if a in sleep:
                        waiting+=1
                        drop=int(r[1])
                        n=waiting
                        if g%5:
                            if a=="S4" or (a in ("S5","S7") and drop<=0):
                                n=0
                            elif a=="S7":
                                n=min(2,waiting)
                        assert n==int(r[2])
                        if not n and g>1:
                            assert r[11]==run[g-2][11]
                        waiting-=n
                        assert (r[10]=="-")== (n==0)
                    else:
                        assert int(r[2])==0
                assert waiting==0
            print(a,end,"mean cpu s, segment MB, sleep events, total dreams",
                  round(mean(float(d[-1][9]) for d in data),2),
                  round(mean(int(d[-1][8]) for d in data)/1e6,2),
                  round(mean(sum(int(r[2])>0 for r in d) for d in data),1),
                  sum(int(r[3]) for d in data for r in d))


def key(r):
    return tuple(r[:4])


def score(r):
    w,d,l = map(int,r)
    return 100*(w+0.5*d)/(w+d+l)


def examine():
    boards = [tuple(map(int,r[1:])) for r in rows("roots") if r[0]=="Force"]
    assert len(boards)==len(set(boards))==300
    proofs = defaultdict(list)
    for r in rows("proof"):
        i,out,n,line = r[4:]
        assert int(i)==len(proofs[key(r)]) and 0<int(n)<=5000000
        if out=="F":
            witness(boards[int(i)],line)
        else:
            assert out=="W" and line=="-", "incomplete proof, report separately"
        proofs[key(r)].append(out=="W")
    assert all(len(p)==300 for p in proofs.values())
    matches = {key(r):r for r in rows("matches")}
    acc = {key(r):r for r in rows("accuracy")}
    guided = {key(r):r for r in rows("guided")}
    assert len(guided)==60 and len(matches)==354
    assert matches.keys()==proofs.keys()==acc.keys()
    for r in matches.values():
        assert 2*int(r[4])==sum(map(int,r[5:8]))
    repeats=defaultdict(dict)
    for r in rows("repeat"):
        assert sum(map(int,r[5:]))==4802
        repeats[key(r)][int(r[4])]=score(r[5:])
    assert len(repeats)==75
    assert all(set(r)=={1100041,1100042,1100043} for r in repeats.values())
    def guaranteed(keys):
        return {(k[0],i) for k in keys for i,win in enumerate(proofs[k]) if win}
    start=guaranteed([(s,"Start","0","slow") for s in seeds])
    print("arm step stage  direct guided timed solved double W retained lost new net  repeat% per seed")
    for seed,a,g,stage in matches:
        if seed!="1" or g not in ("0","100","300","500"):
            continue
        ks=[(s,a,g,stage) for s in seeds]
        now=guaranteed(ks)
        direct=mean(score(matches[k][5:8]) for k in ks)
        stats=("-","-")
        if ks[0] in guided:
            assert all(sum(map(int,guided[k][4:7]))==300 for k in ks)
            stats=(round(mean(score(guided[k][4:7]) for k in ks),2),
                   round(mean(float(guided[k][9])/2 for k in ks),2))
        confirm=[]
        if ks[0] in repeats:
            confirm=[mean(repeats[k].values()) for k in ks]
            confirm=[round(x,3) for x in [mean(confirm)]+confirm]
        print(a,g,stage,round(direct,3),*stats,round(sum(int(acc[k][4]) for k in ks)/22.26,2),
              sum(int(acc[k][7]) for k in ks),len(now),len(now&start),len(start-now),
              len(now-start),len(now)-len(start),*confirm)
        if a in sleep and stage=="slow":
            prev=guaranteed([(s,a,g,"pre") for s in seeds])
            print("  session lost/acquired",len(prev-now),len(now-prev))
    print("Direct games",sum(int(r[4])*2 for r in matches.values()),"confirmation games",len(rows("repeat"))*4802)
    print("Timing means",*[round(mean(float(r[i]) for r in guided.values()),2) for i in (10,11)])


def repair():
    for _,a,b,status,line,_ in rows("defences"):
        if status=="F":
            witness((int(a),int(b)),line)
        else:
            assert status=="W" and line=="-"
    for name in ("unchanged","uniform","refuted","divergence"):
        data=[r for r in rows("repair") if r[1]==name]
        assert len(data)==3 and all(sum(map(int,r[8:11]))==4802 for r in data)
        print(name,*(sum(int(r[i]) for r in data) for i in range(2,8)),
              round(mean(score(r[8:11]) for r in data),2))


def transfer():
    known=defaultdict(set)
    boards={}
    records=rows("transfer-proof")
    assert len(records)==5400
    for seed,name,i,a,b,result,n,line in records:
        board=int(a),int(b)
        assert boards.setdefault(i,board)==board and 0<int(n)<=5000000
        if result=="W":
            assert line=="-"
            known[name].add((seed,i))
        else:
            assert result=="F"
            witness(board,line)
    assert len(boards)==300
    assert not set(boards.values()) & {(int(a),int(b)) for _,a,b in rows("roots")}
    for name,w in known.items():
        games=[score(r[2:]) for r in rows("transfer") if r[1]==name]
        assert len(games)==3
        print(name,"W by seed",[sum(k[0]==s for k in w) for s in seeds],
              "W, lost, added, score",len(w),len(known["slow"]-w),len(w-known["slow"]),round(mean(games),2))


if __name__=="__main__":
    check_training()
    examine()
    repair()
    transfer()
