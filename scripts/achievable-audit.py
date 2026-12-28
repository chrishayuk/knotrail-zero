"""Recompute CAPABILITY comparisons from aggregate ledgers. No solver or player."""
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean
import sys
from frozen import check

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/achievable")
seeds = ("101", "102", "103", "1", "2", "3")
methods = "original entry game portfolio execution simple unprotected 250 500 750".split()
heads = "game portfolio execution gap simple".split()
gate = "random prior uncertain risk alternative".split()
direct = "entry unprotected game portfolio execution simple".split()
players = direct + gate + ["all"]
keys = range(232201, 232206)
arms = ("ordinary", "complement", "random")
draws = range(8)


def rows(name):
    return [s.split() for s in (out/(name+".txt")).read_text().splitlines()[1:]]


def total(series):
    return [sum(col) for col in zip(*series, strict=True)]


def interval(nums):
    ordered = sorted(nums)
    return tuple(ordered[int(p*len(ordered))] for p in (.025, .975))


def training():
    data = []
    for s in seeds:
        v = rows("learn-"+s)
        assert len(v) == 1000
        for i, line in enumerate(v,1):
            g, plies, n, game, portfolio, execution, pc, ec, nodes, moves, games = map(int,line)
            assert g == i and 32 <= n <= 160 and execution <= portfolio <= n-pc
            assert 0 <= game <= n and 0 <= execution <= n-ec and n*6 <= nodes <= n*6*1024
            assert plies >= 32 and games > 0 and moves >= 0
            data.append(list(map(int,line[1:])))
        led = rows("gate-"+s)
        assert len(led) == 80
        for i,(step,method,base,won,kept,scale) in enumerate(led):
            assert int(step) == (i//4+1)*50 and method == heads[[0,1,2,4][i%4]]
            assert int(won) >= int(base) >= int(kept) >= int(base)*.95
            assert float(scale) in (0,.5,1.5,4)
        lines = rows("sixth/lesson-"+s)
        assert len(lines) == 1000
        assert all(int(g)==i and int(n)==32 and 0<=int(miss)<=32
                   for i,(g,n,miss) in enumerate(lines,1))
    print("Shared training, 6000 updates, 192000 menus")
    print("plies proposals game portfolio execution censored_portfolio censored_execution proof_nodes mcts_decisions starts")
    print(*total(data))
    print("Internal gate at 1000")
    for name in ["game","portfolio","execution","simple"]:
        v = [(s,*map(int,line[2:5])) for s in seeds for line in rows("gate-"+s)
             if line[:2]==["1000",name]]
        print(name, *total(r[1:] for r in v), "changed", *(s for s,b,w,k in v if w>b))


def allocation():
    n = 0
    scores = [0]*7
    spent = [0]*7
    difference=0
    for s in seeds:
        by = [0]*7
        count=0
        for line in rows("allocation-"+s):
            entry, test, switch, mask, freq = map(int,line)
            assert switch in (0,1) and (switch or test==entry)
            assert 0<=entry<=2 and 0<=test<=2 and mask<32
            n+=freq
            count+=freq
            flags = [False]+[bool(mask & (1<<i)) for i in range(5)]+[True]
            for i,yes in enumerate(flags):
                by[i]+=yes*freq
                scores[i]+=(test if yes else entry)*freq
            delta = (flags[3]-flags[1])*(test-entry)*50
            difference+=freq*delta
        assert count==8192 and by==[0]+[4096]*5+[8192]
        spent = total([spent,by])
    print("First-decision allocation, menus",n)
    for name,c,p in zip(["none"]+gate+["all"],spent,scores,strict=True):
        print(name,c,round(p*50/n,4))
    print("Uncertain minus random pp",round(difference/n,4))


def games():
    by_name = defaultdict(list)
    paired = defaultdict(list)
    for key in keys:
        a = rows(f"play-{key}")
        b = rows(f"paired-{key}")
        assert [r[:2] for r in a] == [[s,m] for s in seeds for m in players]
        for (s,name,*v),(t,m,line) in zip(a,b,strict=True):
            w,d,l,c,k = map(int,v[:5])
            assert s==t and name==m and w+d+l==4802 and len(line)==2401
            pts = list(map(int,line))
            assert 2*w+d==sum(pts) and max(pts)<=4 and k<=c and (not k if m in direct else k>0)
            by_name[name].append([w,d,l,c,k,float(v[-1])])
            paired[name].append(pts)
    print("Whole games, method games score% rollouts calls us_per_call")
    for name in players:
        w,d,l,c,k,us = total(by_name[name])
        print(name,w+d+l,round((w+d/2)*100/(w+d+l),4),k,c,round(us/c,4))
    # Each block holds both colours, six histories and all opponent RNG
    # streams for the same opening. These are sensitivity intervals, as
    # all 2401 four-move sequences are enumerated.
    for a,b in (("execution","entry"),("uncertain","random"),("uncertain","prior"),
                ("uncertain","entry"),("all","entry")):
        scale=25/(len(seeds)*len(keys))
        delta=[(x-y)*scale for x,y in zip(total(paired[a]),total(paired[b]),strict=True)]
        rng=Random(148691)
        low,high=interval(sum(rng.choices(delta,k=2401))/2401 for _ in range(3000))
        print("Opening resampling pp",a,b,*(round(v,4) for v in (mean(delta),low,high)))
        print("By history pp",*(round(25*sum(sum(x)-sum(y) for x,y in
              zip(paired[a][j::6],paired[b][j::6],strict=True))/(len(keys)*2401),4)
              for j in range(6)))


def boot(boards, pairs):
    # Resample complete board clusters separately within each draw.
    # Subtract paired sums before resampling to reduce the work.
    for a,b in pairs:
        rng=Random(72103)
        delta=[[r[a]-r[b] for r in pop] for pop in boards]
        low,high=interval(sum(sum(rng.choices(d,k=len(d))) for d in delta)
                          for _ in range(3000))
        print("Paired total",a,b,sum(map(sum,delta)),low,high)


def strategy():
    assert len(set((out/"streams.txt").read_text().split()))==8
    ledger=rows("draws")
    assert len(ledger)==8
    tables=defaultdict(list)
    extensions=defaultdict(list)
    clusters=[]
    for i in draws:
        step,before,after=map(int,ledger[i])
        assert step==i and before+600==after
        if i:
            assert int(ledger[i-1][2])==before
        raw=rows(f"panel-{i}")
        assert [(r[0],r[1]) for r in raw]==[(s,m) for s in seeds for m in methods]
        column=defaultdict(list)
        for s,m,*data in raw:
            v=list(map(int,data))
            fixed,bank,old,entry,won,retained,held,new,lost,changed,opening=v
            assert 0<=fixed<=bank<=600 and 0<=won<=opening<=bank and 0<=changed<=600
            assert 0<=retained<=min(won,old) and 0<=held<=min(won,entry)
            assert won-held==new and entry-held==lost
            if m=="original":
                assert old==won==retained
            if m=="entry":
                assert entry==won==held and not changed
            column[m].append(v)
            tables[m].append(v)
        for j in range(6):
            assert len({tuple(column[m][j][:4]) for m in methods})==1
        sums=total(column["execution"])
        fixed,bank,old,entry,won,retained,held,new,lost,changed,opening=sums
        print("Panel",i,*sums,"realised%",round(100*won/bank,2),
              "retained%",round(100*retained/old,2),"both",won*100>=55*bank and retained*10>=9*old)
        larger=defaultdict(int)
        extra=rows(f"extension-{i}")
        assert [r[:2] for r in extra]==[[s,m] for s in seeds for m in arms]
        for s,m,*data in extra:
            novel,alone,available,expanded,added,composed=map(int,data)
            assert available==column["entry"][seeds.index(s)][1]
            assert available<=expanded<=600 and 0<=composed<=added==expanded-available
            assert added-composed<=alone<=expanded and novel<=600
            larger[m]+=expanded
            extensions[m].append(list(map(int,data)))
        board=[]
        for line in rows(f"clusters-{i}"):
            *vals,count=map(int,line)
            assert len(vals)==16 and max(vals)<=6 and min(vals)>=0 and count>0
            board.extend([vals]*count)
        assert len(board)==600
        assert total(board)==[total(column[m])[4] for m in methods]+[bank,retained,held]+[larger[a] for a in arms]
        clusters.append(board)
    print("Direct fixed bank original entry won retained held new lost changed opening")
    for m in methods:
        print(m,*total(tables[m]))
    for j,s in enumerate(seeds):
        print("Execution",s,*total(tables["execution"][j::6]))
    print("Sixth new_openings alone available expanded added composed")
    for m in arms:
        print(m,*total(extensions[m]))
    # Columns 4/1 execution/entry, 13/14/15 ordinary/complement/random.
    boot(clusters,[(4,1),(14,13),(14,15)])
    return total(tables["entry"])


def prediction(entry):
    cohorts=["root","exit","later"]
    targets=["game","bank","execution","bank_if_game","execution_if_bank"]
    totals=defaultdict(list)
    rescue=defaultdict(list)
    for i in draws:
        estimates=rows(f"estimates-{i}")
        expected={(s,c,t,h) for s in seeds for c in cohorts for t in targets for h in heads}
        assert len(estimates)==len(expected)
        for s,c,t,h,*d in estimates:
            expected.remove((s,c,t,h))
            yes,no,auc,w,k,l=map(int,d[:6])
            squared,forecast=map(float,d[6:8])
            assert 0<=auc<=2*yes*no and 0<=squared<=yes+no and 0<=forecast<=yes+no
            bins=[list(map(int,b.split(','))) for b in d[8:]]
            assert len(bins)==10 and total(bins)==[yes,no]
            totals[c,t,h].append([yes,no,auc,2*yes*no,2*w+k,2*(w+k+l),squared,forecast])
        repairs=rows(f"interventions-{i}")
        expected={(s,c,m) for s in seeds for c in cohorts[1:] for m in heads+["any"]}
        assert len(repairs)==len(expected)
        for s,c,m,*d in repairs:
            expected.remove((s,c,m))
            n,b,e,r=map(int,d)
            assert n>=b>=e>=r>=0
            if m=="any":
                assert b==n
            rescue[c,m].append([n,b,e,r])
    for c in cohorts:
        for t in targets:
            sample=[total(totals[c,t,h]) for h in heads]
            assert len({tuple(v[:2]) for v in sample})==1
            yes,no=sample[0][:2]
            print("Forecast",c,t,"yes",yes,"n",yes+no,"prevalence",round(yes/(yes+no),5))
            for name,(_,_,num,den,ok,pairs,squared,forecast) in zip(heads,sample,strict=True):
                print("  ",name,"auc",round(num/den,4) if den else "-",
                      "within",round(ok/pairs,4) if pairs else "-", "pairs",pairs//2,
                      "brier",round(squared/(yes+no),5),"mean",round(forecast/(yes+no),5))
    assert total(rescue["exit","any"])[0]==entry[1]-entry[4]
    assert total(rescue["later","any"])[0]==entry[-1]-entry[4]
    for c in cohorts[1:]:
        for m in heads+["any"]:
            print("One intervention",c,m,*total(rescue[c,m]))


if __name__=="__main__":
    check(out/"freeze.sha256")
    training()
    allocation()
    games()
    prediction(strategy())
