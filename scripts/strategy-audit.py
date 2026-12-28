"""Read the saved ledgers without retraining or inspecting sealed tasks."""
from pathlib import Path
from collections import defaultdict, Counter
from statistics import mean, correlation
import sys

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]/"results/strategy"


def rows(name):
    return [s.split() for s in (ROOT / (name+".txt")).read_text().splitlines()
            if s and not s.startswith("#")]


def hazards():
    turns = [r.split() for r in Path("results/future/turns.txt").read_text().splitlines()[1:]]
    for method in ("Uniform","Average"):
        cohort = [r for r in turns if r[1]==method and r[5]=="1"]
        assert len(cohort)==293
        print(method, "turn / reached / failed / completed / failure rate")
        for n in range(1,1+max(int(r[9]) for r in cohort)):
            reached = [r for r in cohort if int(r[9])>=n]
            fails = sum(int(r[9])==n and r[6]=="0" for r in reached)
            wins = sum(int(r[9])==n and r[6]=="1" for r in reached)
            print(n,len(reached),fails,wins,f"{fails/len(reached):.2%}")


def collective(prefix):
    for arm in ("Sequence","Terms","Random"):
        data = []
        for s in range(1,4):
            for g in (8,11,15):
                trials = rows(f"{prefix}groups-{s}-{g}")
                assert len(trials)==288 and len({r[5] for r in trials})==1
                cases = {(int(r[1]),int(r[2])):r for r in trials if r[0]==arm}
                assert len(cases)==96
                for rep in (0,1):
                    assert sorted(int(x) for i in range(48) for x in cases[i,rep][7:]) == list(range(384))
                for i in range(0,48,2):
                    assert all(cases[j,0][7:]==cases[j,1][7:] for j in [i,i+1])
                    data.append((s,[(int(cases[i,t][k])-int(cases[i+1,t][k]))/1024
                                    for t in (0,1) for k in (3,4)]))
        def rho(pairs):
            return round(correlation(*zip(*pairs)),3)
        for seed in (0,1,2,3):
            subset=[x for s,x in data if s==seed or seed==0]
            diagonal=[(a,d) for a,b,c,d in subset] + [(b,c) for a,b,c,d in subset]
            agree=sum(a*d>0 for a,d in diagonal)
            decisive=sum(a*d!=0 for a,d in diagonal)
            print(arm,seed,"different both / probes / training / agree / decisive / mean absolute effect",
                  rho(diagonal),rho([(a,b) for a,b,c,d in subset]+[(c,d) for a,b,c,d in subset]),
                  rho([(a,c) for a,b,c,d in subset]+[(b,d) for a,b,c,d in subset]),
                  agree,decisive,f"{mean(abs(x) for v in subset for x in v):.3%}")


def points(r, offset):
    w,d,l=map(int,r[offset:offset+3])
    assert w+d+l in (300,4802)
    return (w+d/2)/(w+d+l)


def check_scores(prefix):
    q=rows(prefix+"answers")
    table=rows(prefix+"scores")
    assert len(table)==(12 if prefix else 99)
    assert len(q)==len({(a,b) for _,a,b,_ in q})==2542
    assert all(len(bits)==len(table) for *_,bits in q)
    baseline={r[0]:i for i,r in enumerate(table) if r[1]=="Start"}
    extra=rows(prefix+"repeat") if prefix else []
    assert len(extra)==(24 if prefix else 0)
    totals=defaultdict(list)
    for j,r in enumerate(table):
        assert abs(points(r,4)-float(r[3]))<1e-7
        counts=[0]*9
        for k,_,_,bits in q:
            counts[int(k)]+=int(bits[j])
            initial=bits[baseline[r[0]]]
            counts[7]+=bits[j]>initial
            counts[8]+=bits[j]<initial
        assert counts==list(map(int,r[8:]))
        games=[points(r,4)]+[points(x,3) for x in extra if r[:2]==x[:2]]
        assert len(games)==(3 if prefix else 1)
        totals[r[1],r[2]].append([mean(games),counts[0],counts[3],counts[6],counts[7],counts[8]])
        if prefix:
            print("Confirmation", *r[:2], f"{mean(games):.2%}",counts[0],counts[3],counts[6])
    for (arm,g),data in totals.items():
        assert len(data)==3
        print(prefix,arm,g, f"{mean(v[0] for v in data):.2%}",
              *(round(mean(c),2) for c in list(zip(*data))[1:]))


def joint():
    data=rows("joint")
    assert len(data)==60
    for w,s,g,m,*rest in data:
        ledger=rows(f"joint-{w}-{s}")
        direct,guided=next(r[2:] for r in ledger if r[:2]==[g,m])
        assert len(direct)==len(guided)==300
        assert [direct.count("1"),guided.count("1")]==list(map(int,rest[-2:]))
    for g,m in dict.fromkeys((r[2],r[3]) for r in data):
        sample=[r for r in data if r[2:4]==[g,m]]
        assert len(sample)==6
        print("Joint",g,m,*(f"{mean(points(r,i) for r in sample):.2%}" for i in [6,9]),
              *(round(mean(int(r[i]) for r in sample),2) for i in range(12,18)))


def strategy():
    games=rows("conditional")
    ledger=rows("continuations")
    assert len(games)==18 and len(ledger)==900
    assert all(len(r[4])==6 and len(r[5:])==6 for r in ledger)
    roots=defaultdict(list)
    for seed in ("1","2","3"):
        for r in rows("replies-"+seed):
            roots[seed,r[0]].append(r)
    assert len(roots)==3072
    assert all(sum(r[4]==r[5] for r in group)==1 for group in roots.values())
    flat=[r for group in roots.values() for r in group]
    print(len(flat),"alternative and preferred responses")
    for j,arm in enumerate(["Base","Replay","Reply","Half","Sequence","Shuffled"]):
        group=[r for r in games if r[1]==arm]
        for r in group:
            masks=[x[4] for x in ledger if x[0]==r[0]]
            assert [sum(v[j]=="1" for v in masks),sum(v[j]>v[0] for v in masks),
                    sum(v[j]<v[0] for v in masks)]==list(map(int,r[5:]))
        robust={k for k,rr in roots.items() if all(r[6][j]=="W" for r in rr)}
        preferred=sum(r[6][j]=="W" and r[4]==r[5] for r in flat)
        altered=sum(r[7][j]!=r[7][0] for r in flat)
        print(arm,f"{mean(points(r,2) for r in group):.2%}",
              "force made, gained, lost",*(sum(int(r[k]) for r in group) for k in (5,6,7)),
              "moves changed",altered,"wins vs preferred / all",preferred,len(robust))
    for i,j in ((3,4),(1,4),(5,4)):
        print("force transitions",i,j,sum(x[4][i]<x[4][j] for x in ledger),
              sum(x[4][i]>x[4][j] for x in ledger))


def witness(s, path):
    a,b=s
    for i,digit in enumerate(path):
        x=int(digit)-1
        assert 0<=x<7
        bit=next(1<<(8*y+x) for y in range(6) if not (a|b)&(1<<(8*y+x)))
        a,b=b,a|bit
        win=any((b & (b>>d) & (b>>(2*d)) & (b>>(3*d)))!=0 for d in (1,7,8,9))
        if i+1<len(path):
            assert not win
    assert (win and len(path)%2==0) or (not win and (a|b).bit_count()==42)


def proofs():
    conditional = rows("continuations")
    for file,source,expected in [
        ("proof","continuations",5400),
        ("proof-slow","confirm/answers",3600),
        ("proof-original","../future/answers",5400),
        ("proof-joint","answers",18000)
    ]:
        records=rows(file)
        assert len(records)==expected
        if source=="continuations":
            boards={int(r[1]):(int(r[2]),int(r[3])) for r in conditional}
            assert all(boards[int(r[1])]==(int(r[2]),int(r[3])) for r in conditional)
        else:
            boards={i:(int(a),int(b)) for i,(level,a,b,_) in enumerate(rows(source)) if level=="6"}
        assert len(boards)==300
        status=defaultdict(dict)
        for seed,m,i,outcome,count,path in records:
            assert outcome in ("W","F") and int(count)<=5000000
            if file=="proof-joint":
                window,m=m.split("-",1)
                seed=window+"-"+seed
            key=(seed,int(i))
            assert key not in status[m]
            status[m][key]=outcome
            if outcome=="F":
                witness(boards[int(i)],path)
            else:
                assert path=="-"
        base=next(iter(status.values()))
        for m,cases in status.items():
            assert set(cases)==set(base)
            g=sum(z=="W" and base[k]=="F" for k,z in cases.items())
            l=sum(z=="F" and base[k]=="W" for k,z in cases.items())
            print(file,m,"won",sum(z=="W" for z in cases.values()),"new",g,"lost",l)
        if file=="proof-original":
            old={(s,int(i)+742):r for s,m,i,*r in rows("../future/turns") if m=="Uniform"}
            lost=[k for k,z in base.items() if z=="W" and status["Fast"][k]=="F"]
            assert all(old[k][2]=="1" for k,z in base.items() if z=="W")
            print("lost guarantees by first failure",
                  Counter("passed" if old[k][3]=="1" else "first" if old[k][-1]=="1"
                          else "later" for k in lost))
            print("old opening / old continuation",
                  Counter((status["StartFirst"][k],status["FastFirst"][k]) for k in lost))
        if file=="proof":
            for seed,i,_,_,bits,*_ in conditional:
                for j,m in enumerate(["Base","Replay","Reply","Half","Sequence","Shuffled"]):
                    if status[m][seed,int(i)]=="W":
                        assert bits[j]=="1"
    ablated=rows("ablations")
    assert len(ablated)==900 and all(len(r[-1])==32 for r in ablated)
    print("Changed by individual removal",
          [(s,i,[j for j,z in enumerate(mask) if z!=active]) for s,i,_,active,mask in ablated
           if any(z!=active for z in mask)])


if __name__=="__main__":
    hazards()
    collective("")
    collective("repeat/")
    check_scores("")
    joint()
    check_scores("confirm/")
    strategy()
    proofs()
