"""Post hoc separation of failure to force a win, preventable mistakes and repair."""

import subprocess
from copy import deepcopy
from qualification import load, write, frozen, lab, check_seal, candidate
from diagnose import readout


def solve(label):
    g = label[0]
    info = load(lab / f"{label}-diagnosis.gz")
    rows = info["rows"]
    paths = "".join(" ".join(map(str, r["path"])) + "\n" for r in rows)
    raw = subprocess.check_output([lab / ("optimal-" + g)], input=paths, text=True)
    values = [
        {int(a): int(v) for a, v in (t.split("=") for t in line.split())}
        for line in raw.splitlines()
    ]
    cases = {}
    for i, (r, scores) in enumerate(zip(rows, values, strict=True)):
        a, b = [scores[m] for m in r["actions"]]
        best = max(scores.values())
        assert (not r["a"] or a == 1) and (not r["b"] or b == 1)
        for name, flag in dict(
            unwinnable=best < 1,
            avoidable=best == 1 and not r["a"],
            later=a == 1 and not r["a"],
            missed_win=best == 1 and a < 1,
            suboptimal=a < best,
            better=b > a,
            worse=b < a,
            repair=b == 1 and a < 1,
            novel=r["strict"] and not r["a"],
        ).items():
            if flag:
                cases.setdefault(name, []).append(i)
    eligible = set(info["selections"][0]["all"])
    cases = {
        k: dict(
            all=len(v),
            eligible=len(set(v) & eligible),
            alarm=[len(set(v) & set(sel["alarm"])) for sel in info["selections"]],
            ids=v,
        )
        for k, v in cases.items()
    }
    effects = []
    for h, sel in enumerate(info["selections"]):
        model = load(frozen(g, h, "refute"))["programs"][-1]
        for j, e in enumerate(model["entries"]):
            if not e["accepted"]:
                continue
            muted = deepcopy(model)
            muted["entries"][j]["authority"]["execution"] = False
            disabled = deepcopy(model)
            disabled["entries"][j]["accepted"] = False
            for kind, prog in [("mute", muted), ("remove", disabled)]:
                after = [
                    i for i in sorted(eligible) if candidate(prog, rows[i]["features"])
                ]
                stats = readout(rows, after)
                effects.append(
                    dict(
                        h=h,
                        entry=j,
                        rule=e["rule"],
                        kind=kind,
                        changed=sorted(set(after) ^ set(sel["alarm"])),
                        after=stats,
                    )
                )
    assert len(effects) == 30
    print(
        label,
        {
            k: (v["all"], v["eligible"], round(sum(v["alarm"]) / 6, 2))
            for k, v in cases.items()
        },
    )
    write(
        lab / f"{label}-avoidable.gz", dict(values=values, cases=cases, effects=effects)
    )


if __name__ == "__main__":
    check_seal()
    for label in ["c0", "c1", "o0", "o1"]:
        solve(label)
