"""Verify the crossover, report joint failures and retain per-ability counts."""
from pathlib import Path
from statistics import mean
from collections import defaultdict

root=Path(__file__).resolve().parents[1]/"results"/"context"


def rows(name):
    return [x.split() for x in (root/(name+".txt")).read_text().splitlines()
            if x and not x.startswith("#")]


def correct(bits):
    return {i for i, bit in enumerate(bits) if bit=='1'}


def read():
    table=rows("assessment")
    answers={(seed,arm):[correct(solved),correct(first),correct(second)]
             for seed,arm,solved,moves,first,second in rows("answers")}
    assert len(table)==len(answers)==39
    for row in table:
        seed, arm=row[:2]
        q, t, d=answers[seed,arm]
        assert [len(q),len(t),len(d)]==[int(row[i]) for i in (3,8,9)]
        assert sum(map(int,row[9:13]))==300
        early,late=(answers[seed,version][0] for version in ("early","late"))
        if arm!="early":
            assert list(map(int,row[4:8]))==list(map(len,[(early-late)&q,
                  (late-early)-q,(early&late)-q,q-(early|late)]))
    return table,answers


def overlap(answers):
    qs=rows("questions")
    assert len(qs)==1793
    moves={(s,a):m for s,a,_,m,_,_ in rows("answers")}
    # Compare with the expected three-way intersection if each player's
    # errors were shuffled within positions of the same coarse difficulty.
    strata=defaultdict(set)
    for i,(_,_,value,ply,legal,right) in enumerate(qs):
        strata[value,int(ply)//4,legal,right].add(i)
    for arm in ["early","late","average","combined"]:
        bad=[set(range(len(qs)))-answers[seed,arm][0] for seed in "123"]
        expected=0.
        for group in strata.values():
            a,b,c=(len(group & failures) for failures in bad)
            expected+=a*b*c/len(group)**2
        shared=set.intersection(*bad)
        same=sum(len({moves[s,arm][i] for s in "123"})==1 for i in shared)
        print(arm,"errors",list(map(len,bad)),"all three",len(shared),"same move",same,
              "conditional independence",round(expected,1))
    losses=[answers[s,"early"][0]-answers[s,"late"][0] for s in "123"]
    gains=[answers[s,"late"][0]-answers[s,"early"][0] for s in "123"]
    print("Lost",list(map(len,losses)),"shared losses",len(set.intersection(*losses)),
          "gains",list(map(len,gains)), "persistent common errors",
          len(set(range(len(qs))).difference(*(answers[s,a][0]
              for s in "123" for a in ("early","late")))))
    for arm in ["average","mid","context","replay","combined","protected","ordinary"]:
        recovered=sum(len(l & answers[s,arm][0]) for l,s in zip(losses,"123"))
        given_up=sum(len(g-answers[s,arm][0]) for g,s in zip(gains,"123"))
        print(arm,"recovered",recovered,"sacrificed",given_up)
    for treatment,control in [("context","current"),("combined","replay"),
                              ("combined","ordinary"),("average","mid")]:
        for k,label in [(0,"solved"),(2,"fresh double")]:
            pairs=[(answers[s,treatment][k],answers[s,control][k]) for s in "123"]
            print(treatment,"vs",control,label,"gained/lost",
                  sum(len(a-b) for a,b in pairs),sum(len(b-a) for a,b in pairs))


def main():
    table,answers=read()
    print("Arm / solved % / open double / fresh double / slower / wrong / unresolved / direct %")
    for a in dict.fromkeys(x[1] for x in table):
        subset=[x for x in table if x[1]==a]
        assert len(subset)==3
        print(a,*[round(mean(int(x[k]) for x in subset)*(100/1793 if k in (3,13) else 1),2)
                  for k in (3,8,9,10,11,12,13)])
    overlap(answers)
    for file,n in [("matches",300),("repeat",1000)]:
        records=rows(file)
        assert len(records)==len({tuple(r[:3]) for r in records})==(36 if n==300 else 12)
        for seed,arm,opponent,pts,w,d,l in records:
            assert int(w)+int(d)+int(l)==n
            assert abs((int(w)+int(d)/2)/n-float(pts))<1e-6
        for a in dict.fromkeys(x[1] for x in records):
            print(file,a,*(round(mean((int(x[4])+int(x[5])/2)/n for x in records
                                     if x[1:3]==[a,op])*100,2) for op in ["early","late"]))


if __name__=="__main__":
    main()
