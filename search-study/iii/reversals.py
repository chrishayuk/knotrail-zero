"""Retrospective interventions. All solver access is outside learning."""

from pathlib import Path
import json
import subprocess
from spend import table

records = Path("search-study/data")
r = json.loads(Path("work/crossover/pons.json").read_text())["positions"]
actions = {
    i: (records / f"moves-{i}.txt").read_text().splitlines() for i in (1, 2, 3, 4, 7)
}


def hit(index, a):
    scores = r[index]["scores"]
    assert scores[int(a)] != -1000
    return int(
        (scores[int(a)] > 0) - (scores[int(a)] < 0)
        == (max(scores) > 0) - (max(scores) < 0)
    )


ids = [i for i, x in enumerate(actions[2]) if hit(i, x[-2]) != hit(i, x[-1])]
spoiled = {i for i in ids if hit(i, actions[2][i][-2])}
assert len(spoiled) == 82 and len(ids) == 291 and 201 in spoiled
counts = [100, 281, 282, 1000, 8337, 8338, 10000]


def arm(name, requests):
    stream = "".join(f"{n} 0 {421070 + i} " + r[i]["moves"] + "\n" for n, i in requests)
    output = subprocess.check_output(
        ["work/iii/control", "ablate", name], input=stream, text=True
    )
    result = []
    for w, (n, i) in zip(output.splitlines(), requests, strict=True):
        move, budget, _ = w.split()
        assert n == int(budget)
        if name == "II" and n in [100, 1000]:
            assert move == actions[2][i][-2 if n == 100 else -1]
        result.append(move)
    return result


rows = []
methods = {}
for name in ["uct", "neutral", "policy", "evaluation", "I", "II"]:
    m = arm(name, [(n, 201) for n in counts] + [(1000, i) for i in ids])
    rows.append([name, *[int(a) + 1 for a in m[: len(counts)]]])
    methods[name] = dict(zip(ids, m[len(counts) :], strict=True))
for mode in (3, 4, 7):
    methods[f"depth{mode}"] = {i: actions[mode][i][-1] for i in ids}
table("example.csv", "arm " + " ".join(map(str, counts)), rows)
table(
    "exceptions.csv",
    "row phase verdict " + " ".join(methods),
    [
        [
            i,
            len(r[i]["moves"]),
            "spoiled" if i in spoiled else "corrected",
            *[m[i] for m in methods.values()],
        ]
        for i in ids
    ],
)
summary = []
for role, m in methods.items():
    for phase, lo, hi in [
        ("all", 0, 42),
        ("early", 0, 11),
        ("middle", 12, 25),
        ("late", 26, 42),
    ]:
        good = [i for i in ids if i not in spoiled and lo <= len(r[i]["moves"]) <= hi]
        bad = [i for i in spoiled if lo <= len(r[i]["moves"]) <= hi]
        summary.append(
            [
                role,
                phase,
                len(bad),
                sum(hit(i, m[i]) for i in bad),
                len(good),
                sum(hit(i, m[i]) for i in good),
            ]
        )
table("replay.csv", "arm phase spoiled recovered corrected preserved", summary)
