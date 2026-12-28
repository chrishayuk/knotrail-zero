"""Check proposal identities, oracle counts, protected transitions and paired panels."""
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from sys import argv

from frozen import check

if not __debug__:
    raise RuntimeError("Enable assertions")
out=Path(argv[1]) if len(argv)>1 else Path("results/interfere")
past=Path("results/behaviour")
seeds=[101,102,103,1,2,3]
for m in ["achievable","realise","handoff","handoff-replica","accumulate","behaviour"]:
    check(Path("results")/m/"freeze.sha256")
check(Path("results/accumulate/players.sha256"))
if (out/"freeze.sha256").exists():
    check(out/"freeze.sha256")


def rows(name,folder=out):
    return [line.split() for line in (folder/(name+".txt")).read_text().splitlines()[1:]]


def sums(data):
    return [sum(x) for x in zip(*data,strict=True)]


def diagnostics():
    summary = rows("trace-summary")
    assert [int(r[0]) for r in summary]==seeds
    mapped, bounds=[],[]
    for s,line in zip(seeds,summary,strict=True):
        trials=[r for r in rows(f"trials-{s}",past) if r[0]=="archive"]
        m=rows(f"map-{s}")
        changed=0
        for j,(v,prior) in enumerate(zip(m,trials,strict=True),1):
            v=list(map(int,v))
            assert v[0]==j and [v[x] for x in [1,2,4,5,6]]==list(map(int,prior[3:]))
            assert 0<=v[4]+v[5]<=v[3]<=v[2]
            assert v[5]==v[10]+v[11]==v[13]+v[14]
            assert v[16]<=v[5] and v[17]<=v[13] and v[17]<=v[16]
            assert v[6]==(v[4]>0 and not v[5]) and v[8]<=v[7]
            changed+=v[3]
            mapped.append(v)
        assert changed==int(line[1])
        fixed=rows(f"fixed-{s}")
        assert len(fixed)==len(m)
        oracle=rows(f"oracle-{s}")[0]
        data=list(map(int,oracle[:-1]))
        assert data[3]==sum(int(v[-1])>0 for v in fixed)
        assert data[3]*(data[3]-1)==2*data[8]+data[9]
        assert data[6]<=data[5]<=2**data[4] and data[7]<=data[2]-data[1]
        endpoints={m:(int(n),t) for m,j,n,t in rows(f"tables-{s}",past) if j=="0"}
        assert endpoints["ab"][0]==data[1] and endpoints["archive"][0]<=data[1]+data[7]
        assert endpoints["archive"][1]==oracle[-1]
        bounds.append(data)
    totals=sums(mapped)
    print("Replay trials checked changed gains losses accepted",len(mapped),*totals[2:7])
    print("Damaging any_collision strong_collision exact_state_overlap",*(sum(v[i]>0 for v in mapped) for i in [5,7,8,9]))
    print("Address counts broad strong",*totals[7:9])
    print("Losses first later owner_only single_break downstream restored_by_one shared strong",*totals[10:])
    print("Map root_trials decision_differences distinct_nodes roots ever_gained ever_lost later_single equal_board_conflicts separable_by_owner",*sums([int(n) for n in r[1:]] for r in summary))
    print("Fixed oracle roots ab union damaged survivors tables valid best compatible_pairs ordered_overwrites successes successes_overwrite best_pair best_overwrite",*sums(bounds))
    return dict(zip(seeds,bounds,strict=True))


def training(bounds):
    trials=defaultdict(list)
    acceptance={}
    for s in seeds:
        n,b,union=bounds[s][:3]
        assert len(rows(f"labels-{s}"))==union-b
        for arm in ["fit","lock"]:
            prev=b
            for name,*fields in rows(f"{arm}-{s}"):
                row=list(map(int,fields))
                ab,t,ts,won,g,l,sg,sl,miss,other,pg,pl,ok,cells,tests,depth,size=row
                assert (out/"rules"/f"{s}-{name}.txt").stat().st_size==size
                assert ab==b and b<=t<=union and l==0 and won==b+g==t-miss+other<=n
                assert won==prev+pg-pl and 0<=ts<=128 and sg<=128 and sl<=miss
                assert ok==(name.startswith(("step","lock")) and pg>0 and pl==0)
                if ok:
                    prev=won
                acceptance[s,name]=ok
                trials[name].append(row)
    print("Training name union won added_ab lost_ab sampled_wins missed_union outside_union accepts cells tests max_depth bytes")
    assert len(trials)==31
    for name,v in trials.items():
        z=sums(v)
        assert len(v)==6
        print(name,*(z[i] for i in [1,3,4,5,6,8,9,12,13,14]),max(r[15] for r in v),z[16])
    return acceptance


def sample():
    points=[]
    methods=["step10","lock10","votes","depth4","depth6","support"]
    for s in seeds:
        cases=rows(f"sample-{s}")
        assert len(cases)==128
        old={int(v[1]) for v in rows(f"patches-{s}",past) if int(v[0])>=10}
        assert old=={int(r[0]) for r in cases if r[1]=="1"}
        expected={r[0]:int(r[7]) for path in ["fit","lock"] for r in rows(f"{path}-{s}")}
        for i,m in enumerate(methods):
            assert sum(int(v[i+2]) for v in cases)==expected[m]
        points.extend([int(v) for v in row[1:]] for row in cases)
    print("Original failures, number with a historical patch",len(points),sum(r[0] for r in points))
    print("Method won_original_patchable won_others")
    for j,m in enumerate(methods,1):
        print(m,*(sum(r[j] for r in points if r[0]==group) for group in [1,0]))


def exam(accepted):
    ledger=rows("draws")
    assert len(ledger)==4
    for i,r in enumerate(ledger):
        assert list(map(int,r))==[i,7093970+600*i,7094570+600*i]
    names=(out/"clusters.txt").read_text().splitlines()[0].split()[1:-1]
    assert len(names)==len(set(names))==34
    by=defaultdict(list)
    for s in seeds:
        for name, panel, *raw in rows(f"audit-{s}"):
            assert int(panel)==len(by[s,name]) and name in names
            r=list(map(int,raw))
            w,k,g,l,k0,g0,l0,hist,rec,nov,comp,old,ko,tg,tl=r
            assert w==k+g==k0+g0 and g0==rec+nov and hist<=rec and comp<=g0
            assert ko<=min(old,w) and 0<=min(r)<=max(r)<=600
            by[s,name].append(r)
        for m in names:
            assert len(by[s,m])==4
            for i,r in enumerate(by[s,m]):
                assert r[1]+r[3]==by[s,"ab"][i][0]
                assert r[4]+r[6]==by[s,"entry"][i][0]
        for pref in ["step","lock"]:
            prev="ab"
            for j in range(1,11):
                name=pref+str(j)
                for row,last in zip(by[s,name],by[s,prev],strict=True):
                    assert row[0]==last[0]+row[-2]-row[-1]
                if accepted[s,name]:
                    prev=name
    print("Fresh name wins kept_ab gains losses kept_entry gains losses historical896 recovery discovery composition old kept_old transition_gains transition_losses")
    for m in names:
        print(m,*sums(r for s in seeds for r in by[s,m]))
    print("History path accepted longest_lossless transitions_to_accepted")
    for s in seeds:
        for pref in ["step","lock"]:
            results=[]
            longest=streak=0
            for j in range(1,11):
                m=pref+str(j)
                if accepted[s,m]:
                    g,l=sums(by[s,m])[-2:]
                    streak=(streak+1) if g>0 and l==0 else 0
                    longest=max(longest,streak)
                    results.append(f"{j}={g}/{l}")
            print(s,pref,len(results),longest,*results)
    print("History method won gains losses_vs_ab")
    for s in seeds:
        for m in ["ab","archive","depth4","step10","lock10","support"]:
            w,_,g,l,*_=sums(by[s,m])
            print(s,m,w,g,l)
    groups=[[] for _ in range(4)]
    for i,*counts,n in rows("clusters"):
        v=dict(zip(names,map(int,counts),strict=True))
        assert 0<=min(v.values())<=max(v.values())<=6 and int(n)>0
        groups[int(i)].extend([v]*int(n))
    for i,group in enumerate(groups):
        assert len(group)==600
        for m in names:
            assert sum(r[m] for r in group)==sum(by[s,m][i][0] for s in seeds)
    print("Paired differences against A+B with 95% board intervals")
    for m in ["lock10","step10","votes","depth4","support","archive","entry"]:
        rng=Random(238103)
        sim=[0]*4000
        diff=0
        for group in groups:
            xs=[r[m]-r["ab"] for r in group]
            diff+=sum(xs)
            for i in range(4000):
                sim[i]+=sum(rng.choices(xs,k=len(xs)))
        sim.sort()
        print(m,diff,sim[100],sim[3900])


def play():
    totals=defaultdict(list)
    for key in range(238100,238103):
        batch=rows(f"play-{key}")
        assert len(batch)==len({(s,m) for s,m,*_ in batch})==48
        for s,m,w,d,l,c,cpu in batch:
            assert int(s) in seeds and int(w)+int(d)+int(l)==4802
            totals[m].append([4802,int(w)+int(d)/2,int(c),float(cpu)])
    print("Method games score_percent thread_us_per_move")
    for m,v in totals.items():
        assert len(v)==18
        n,pts,c,cpu=sums(v)
        print(m,n,round(100*pts/n,4),round(cpu/c,4))


if __name__=="__main__":
    acceptance=training(diagnostics())
    sample()
    exam(acceptance)
    play()
