import random, runpy, sys
from pathlib import Path
from events import ask, roles, run, seed

sys.path.insert(0, "neural")
from player import position, result, play, legal


def panel():
    d=runpy.run_path("championship2/openings.py")
    seen,key=d["seen"],d["key"]
    for name in ("work/iii/clock.txt","search-study/twin/results/roots.txt","search-study/data/openings.txt"):
        path=Path(name)
        if path.exists():
            seen.update(key(s) for s in path.read_text().splitlines() if len(s)==6 and s.isdigit())
    rng=random.Random(4631001)
    roots=[]
    while len(roots)<512:
        line="".join(str(rng.randrange(7)) for _ in range(6))
        if key(line) not in seen:
            seen.add(key(line))
            roots.append(line)
    return roots


def choose(role,line,rng,n,us):
    if role=="arena":
        r=ask(["work/iii/external"], f"{n} {us} {line}", "work/cup/check").split()
        if n==us==0:
            assert len(r)==8
            return max(legal(position(line)),key=lambda a:float(r[1+a])),0,None
    elif role.startswith("old-"):
        model="results/championship/"+role[4:]+".model"
        a,t=ask(["target/release/examples/challenge",model,str(n),"0"],f"{rng} {line}").split()
        return int(a),n,round(float(t),2)
    else:
        j=(*roles,"uct").index(role)
        r=ask(["championship2/target/release/cup-c4"],f"{j} {n} {us} {rng} {line}").split()
    a,count,t=r
    assert us or int(count)==n
    return int(a),int(count),round(float(t),2)


def game(i,root,a,b,n,us,seat):
    line=root
    s=position(line)
    credit=[0.,0.]
    log=[]
    while result(s) is None:
        side=len(line)%2
        role=a if side==seat else b
        sims=0 if us or role in ("direct","old-direct") else n if role in ("arena","uct") else 100
        credit[side]+=us
        move,k,cpu=choose(role,line,seed("c",i,len(line)),sims,max(1,round(credit[side])) if us else 0)
        assert move in legal(s)
        credit[side]-=cpu or 0
        log.append([k,cpu])
        line+=str(move)
        s=play(s,move)
    return [line,result(s)*(-1)**((seat+len(line))%2),log]


if __name__=="__main__":
    for role in (*roles,"uct","arena","old-direct","old-guided","old-champion"):
        choose(role,"102264",50,0 if role.endswith("direct") else 100,0)
    run("c",panel(),game)
