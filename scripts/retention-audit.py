"""Cross-check recorded results independently of training and simulation."""
import hashlib
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "results" / "retention"


def rows(name):
    return [row.split() for row in (root / f"{name}.txt").read_text().splitlines()
            if not row.startswith("#")]


def points(line):
    w, d, l = map(int, line)
    assert w+d+l == 4802
    return (w+d/2)/4802


def reflect(s):
    return tuple(sum(((v >> (8*y+x)) & 1) << (8*y+6-x)
                     for x in range(7) for y in range(6)) for v in s)


selected = root / "models" / "3-confirmed.policy"
assert hashlib.sha256(selected.read_bytes()).hexdigest() in (root / "confirmation-plan.md").read_text()
assert selected.read_bytes() == (root / "models" / "3-001-3.policy").read_bytes()
assert len(rows("storage")) == 600
assert len(rows("terms")) == 136
assert len(rows("interventions")) == 1049
for window in ("3", "6"):
    for seed in ("101", "102", "103"):
        milestones = [x for x in rows("long") if x[:2] == [window, seed] and x[4] == '2401']
        assert [int(x[2]) for x in milestones] == [5, 15, 25, 50, 75, 100]
        for m in milestones:
            assert abs(points(m[6:9]) - float(m[5])) < 1e-6

# Reproduction of the older match streams, including the action-level replay.
previous = {}
for line in (root.parent / "composition" / "repeats-100.txt").read_text().splitlines():
    words = line.split()
    if line.startswith("# match seed"):
        key = words[-1]
    elif line.startswith("starts-3-"):
        previous[key, words[1]] = words[4:7]
matches = rows("matches")
assert len(matches) == 144
for key, gen, w, d, l, down, up in rows("game-changes"):
    if gen in ("5", "14"):
        assert previous[key, "5" if gen == "5" else "15"] == [w,d,l]
        arm = "early" if gen == "5" else "late"
        assert next(x[4:7] for x in matches if x[:3] == ["3",arm,key]) == [w,d,l]
assert len(rows("game-losses")) == sum(int(x[5]) for x in rows("game-changes") if x[1]=="14")
for x in rows("evaluation"):
    played = [m for m in matches if m[:2]==x[:2] and m[3]=="4"]
    assert len(played)==5
    assert abs(sum(points(m[4:7]) for m in played)/5-float(x[2])) < 1e-7
assert len(rows("confirmation-matches")) == 54
for x in rows("confirmation-matches"):
    assert abs(points(x[5:8])-float(x[4])) < 1e-7

domains = {"open": set(), "confirmation": set()}
scores = Counter()
losses = {(x[0],x[1]): x for x in rows("lost")}
assert len(losses)==202
answers = rows("answers")
assert len(answers) == 2*3*2542
for suite, seed, kind, idx, mine, theirs, a,b,c in answers:
    s = int(mine), int(theirs)
    if seed == "3":
        domains[suite].add(min(s,reflect(s)))
        if suite == "open":
            assert ((kind,idx) in losses) == (a=="1" and b=="0")
    for arm, bit in zip(("early","late","confirmed"), (a,b,c)):
        scores[suite,seed,arm,kind] += int(bit)
assert len(domains["confirmation"]) == 2542
assert domains["confirmation"].isdisjoint(domains["open"])
for x in rows("lost"):
    bits=x[2]
    assert int(x[3]) == bits.index("0")+5
    assert int(x[4]) == bits.rindex("1")+6
kinds = ("exam","win","block","double","prevent","prepare","force")
for x in rows("confirmation"):
    assert [scores["confirmation",x[0],x[1],k] for k in kinds] == list(map(int,x[4:]))
for x in rows("orders"):
    if x[1]=="3":
        assert [scores["open",x[0],"confirmed",k] for k in kinds] == list(map(int,x[7:]))
print("Audited 600 generations, 24 arm results, 54 confirmation matches and 15,252 answer records.")
