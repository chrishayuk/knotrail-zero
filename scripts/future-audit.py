"""Read-only checks and descriptive statistics for the future-value experiment."""
from collections import defaultdict
from pathlib import Path
from statistics import correlation, mean
import sys

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "results/future"
SEEDS = ("1", "2", "3")
METHODS = ("Uniform", "Grouped", "Linked", "Future", "Protected", "Uncertain")


def rows(name):
    return [r.split() for r in (ROOT / (name + ".txt")).read_text().splitlines()
            if r and not r.startswith("#")]


def corr(data):
    return round(correlation(*zip(*data)), 4)


def counterfactual():
    pred = {tuple(r[:4]): tuple(map(float, r[4:])) for r in rows("predictions")}
    weights = {s: list(map(float, w)) for s, *w in rows("models")}
    assert len(pred) == 1152
    repeats = []
    local = []
    for seed in SEEDS:
        for g in ("8", "11", "15"):
            tests = rows(f"pairs-{seed}-{g}")
            crossed = rows(f"cross-{seed}-{g}")
            assert len(tests) == len(crossed) == 256
            assert len({r[19] for r in tests}) == 1
            assert len({tuple(r[3:5]) for r in tests}) == 128
            for i in range(64):
                scores = []
                for rep in range(2):
                    j = rep * 128 + 2 * i
                    a, b = tests[j:j+2]
                    al, bl = crossed[j:j+2]
                    for k, (r, alt) in enumerate(((a, al), (b, bl))):
                        assert r[:3] == [str(i), str(rep), str(k)] == alt[:3]
                        assert r[3:16] == tests[j%128+k][3:16]
                        assert 0 <= int(r[16]) <= 512 and 0 <= int(alt[3]) <= 512
                        assert len(r[20]) == 64
                    x, y = pred[seed, g, str(i), str(rep)]
                    dx = [float(a[k]) - float(b[k]) for k in range(6, 16)]
                    assert abs(x - sum(u*v for u, v in zip(dx, weights[seed]))) < 1e-12
                    assert y == (int(a[16])-int(b[16]))/512
                    other = (int(al[3])-int(bl[3]))/512
                    scores.append([y, other] if rep == 0 else [other, y])
                    for r, control, sign in ((a, b, 1), (b, a, -1)):
                        local.append((float(r[15]), float(r[17])-float(control[18]),
                                      sign * (y+other)/2))
                repeats.append((seed, x, *scores[0], *scores[1]))
    print("Different training and different probes", corr([(a,d) for _,_,a,b,c,d in repeats]))
    print("Same training, different probes", corr([(a,b) for _,_,a,b,c,d in repeats] +
                                                   [(c,d) for _,_,a,b,c,d in repeats]))
    print("Different training, same probes", corr([(a,c) for _,_,a,b,c,d in repeats] +
                                                   [(b,d) for _,_,a,b,c,d in repeats]))
    print("Mean own support change", f"{mean(y for _,y,_ in local):+.3%}",
          "correlation with game effect", corr([(y,z) for _,y,z in local]))
    for i in range(4):
        group = sorted(local)[576*i:576*(i+1)]
        print("Overlap quartile", i+1, "mean overlap, own support change, game change",
              *(f"{mean(col):+.3%}" for col in zip(*group)))
    for group in ("1", "2", "3", "123"):
        pairs = [(x,(a+d)/2) for s,x,a,b,c,d in repeats if s in group]
        print("held", group, "correct / decisive", sum(x*y > 0 for x,y in pairs),
              sum(y != 0 for x,y in pairs), "r", corr(pairs), "vs random",
              f"{mean(y/2 if x>0 else -y/2 for x,y in pairs):+.4%}")


def audit_streams():
    table = rows("scores")
    bits = rows("answers")
    assert len(table) == len({tuple(r[:3]) for r in table}) == 87
    assert len(bits) == len({tuple(r[1:3]) for r in bits}) == 2542
    assert all(len(s) == 87 and set(s) <= set("01") for *_,s in bits)
    start = {r[0]: i for i,r in enumerate(table) if r[1] == "Start"}
    for seed in SEEDS:
        for arm in METHODS:
            run = rows(f"stream-{seed}-{arm}")
            assert [int(r[0]) for r in run] == list(range(1,101))
            assert all(r[1] == "256" and r[4] == "64" and int(r[3]) % 4 == 0 for r in run)
            assert len({r[8] for r in run}) == 100
            for g in (25,50,75,100):
                assert (ROOT / f"stream-{seed}-{arm}-{g}.policy").is_file()
    for i,r in enumerate(table):
        w,d,l = map(int,r[4:7])
        assert w+d+l == 4802 and abs(float(r[3]) - (w+d/2)/4802) < 1e-7
        counts = [0]*7
        gained = lost = 0
        for k,_,_,answers in bits:
            counts[int(k)] += int(answers[i])
            gained += answers[i] > answers[start[r[0]]]
            lost += answers[i] < answers[start[r[0]]]
        assert counts+[gained,lost] == list(map(int,r[8:]))
    print("Arm / points by checkpoint / solved / double / force / gained / lost / adaptation before and after")
    adapt = [r for s in SEEDS for r in rows(f"adapt-{s}")]
    for arm in ("Start", *METHODS, "Average"):
        pts = []
        for g in ([0] if arm == "Start" else [25,50,75,100]):
            group = [r for r in table if r[1:3] == [arm,str(g)]]
            assert len(group)==3
            pts.append(mean((int(r[4])+int(r[5])/2)/4802 for r in group))
        learning = []
        for t in range(5):
            data = [int(r[3])/2048 for r in adapt if r[1:3]==[arm,str(t)]]
            assert len(data)==12
            learning.append(mean(data))
        print(arm, *(f"{p:.2%}" for p in pts),
              *(round(mean(int(r[k]) for r in group),2) for k in (8,11,14,15,16)),
              f"{learning[0]:.2%}",f"{learning[-1]:.2%}",
              f"{learning[-1]-learning[0]:+.2%}")


def matches():
    scores = defaultdict(list)
    for s,name,stream,w,d,l in rows("confirm"):
        assert int(w)+int(d)+int(l)==4802
        scores[name,s].append((int(w)+int(d)/2)/4802)
    for arm in ("Start","Uniform","Average"):
        assert all(len(scores[arm,s])==3 for s in SEEDS)
        data = [mean(scores[arm,s]) for s in SEEDS]
        print("confirm",arm,*(f"{v:.2%}" for v in data+[mean(data)]))
    selection = rows("selection")
    for name in ("Early","Late","Select"):
        group = [r for r in selection if r[1]==name]
        assert len(group)==3 and all(sum(map(int,r[2:5]))==500 for r in group)
        print("vs full average", name,
              f"{mean((int(r[2])+int(r[3])/2)/500 for r in group):.2%}")
    for seed in SEEDS:
        probes = rows(f"select-{seed}")
        assert len(probes)==6144
        test = [r for r in probes[4096:] if float(r[6])]
        print("selector",seed,"correct decisive disagreements",
              sum(float(r[5])*float(r[6])>0 for r in test),"/",len(test))


def consequences():
    turns = rows("turns")
    assert len(turns) == len({tuple(r[:3]) for r in turns}) == 6300
    for m in (*METHODS,"Average"):
        group = [r for r in turns if r[1]==m]
        assert len(group) == 900
        lost = [r for r in group if r[5:7]==["1","0"]]
        for r in lost:
            if r[9]=="1":
                assert r[8]=="0"
        print(m, "lost, first turn, later turn, old first restores, old continuation restores",
              len(lost), sum(r[9]=="1" for r in lost),sum(int(r[9])>1 for r in lost),
              sum(int(r[7]) for r in lost),sum(int(r[8]) for r in lost))
    data = rows("reacquire")
    assert len(data)==len({tuple(r[:2]) for r in data})==192
    for j in (5,6):
        masks = [r[j] for r in data]
        assert all(len(mask)==8 and set(mask)<=set("01") for mask in masks)
        print("replay" if j==5 else "control","recovered at steps 1..8",
              *(sum(m[i]=="1" for m in masks) for i in range(8)),
              "ever",sum("1" in m for m in masks),
              "last three",sum(m.endswith("111") for m in masks),
              "mean final score", f"{mean(int(r[j+2])/512 for r in data):.2%}")


def whole():
    answers = rows("whole-answers")
    assert [r[:3] for r in answers] == [r[:3] for r in rows("answers")]
    scores = rows("whole")
    assert len(scores) == 6
    for s in SEEDS:
        records = rows(f"history-{s}")
        assert [int(r[0]) for r in records] == list(range(1,101))
        assert all(982 < int(r[1]) <= 1024 for r in records)
    for i,r in enumerate(scores):
        assert sum(map(int,r[2:5])) == 4802
        for j,level in enumerate(("0","3","6")):
            assert sum(int(row[3][i]) for row in answers if row[0]==level) == int(r[5+j])
    for arm in ("Scattered","Whole"):
        group = [r for r in scores if r[1]==arm]
        print(arm,f"{mean((int(r[2])+int(r[3])/2)/4802 for r in group):.2%}",
              *(round(mean(int(r[i]) for r in group),2) for i in (5,6,7)))


if __name__=="__main__":
    counterfactual()
    audit_streams()
    matches()
    consequences()
    whole()
