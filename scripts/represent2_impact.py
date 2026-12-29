"""Frozen scorer interventions on the same fresh boards and bounded proofs."""

import subprocess
from collections import defaultdict

import numpy as np

from privileged_data import save
from represent2_mine import exe, root
from represent2_audit import select
from represent2_replication import templates
from represent2_dev import status
from represent2_scores import table
from represent2_report import grouped, source
from represent2_exam import config, populations, proof_cases


def act(command, arg, states):
    return subprocess.check_output(
        [exe, command, *arg], text=True, input="\n".join(states) + "\n"
    ).splitlines()


def interventions(spec, masks):
    yield "whole", spec
    if len(spec) == 3:
        yield "ungated", spec[:2]
    base = spec if len(spec) == 3 else [*spec, "-"]
    for what in ["all", *[f"{m:x}" for m in sorted(masks)]]:
        yield what, [*base, what]
    if "tree" in spec[0] or "mixed" in spec[0]:
        yield "second", [*base, "second"]


def main():
    cfg = config()
    masks = select("full", 2938)
    code = templates(masks)
    panels = populations()
    offset = len(panels["held"]) + len(panels["public"])
    states, labels = zip(*panels["fresh"])
    category = np.array([status(s, code) for s in states])
    groups = np.array([int(r[0]) for r in source()])
    y = np.array([["XLDW".index(c) for c in v] for v in labels])
    best = y.max(1)
    con = ((y > 0) & (y < best[:, None])).any(1)
    scores = {}
    rules = []
    for line in (root / "decisions.txt").read_text().splitlines():
        name, text = line.split()
        a = np.array(list(map(int, text[offset : offset + len(states)])))
        scores[name] = a
        ok = y[np.arange(len(y)), a] == best
        for t in np.unique(category):
            sel = con & (category == t)
            rules.append([name, t, sel.sum(), ok[sel].sum(), *grouped(ok, sel, groups)])
    table("applicability", "model group n correct pct low high", rules)
    held = defaultdict(set)
    for r in (root / "proofs.txt").read_text().splitlines():
        name, s, won, _, _ = r.split()
        if won == "W":
            held[name].add(s)
    proofs = proof_cases()
    rows = []
    paths = []
    decisions = []
    for name in ("primary", "runner", "spread", "rule", "self-307051", "self-307052"):
        for intervention, args in interventions(cfg["spec"][name], masks):
            a = np.array(list(map(int, act("play", args, states))))
            got = y[np.arange(len(y)), a]
            assert min(got) > 0
            ok = got == best
            if intervention == "whole":
                assert np.array_equal(a, scores[name])
                base = ok.copy()
            if intervention == "ungated" and name in ("primary", "runner", "rule"):
                other = {
                    "primary": "ungated",
                    "runner": "runner-plain",
                    "rule": "mixed",
                }[name]
                assert np.array_equal(a, scores[other])
            won = set()
            for line, s in zip(act("verify", args, proofs), proofs, strict=True):
                pos, flag, n, path = line.split()
                assert pos == s and flag in ("W", "F")
                if flag == "W":
                    won.add(s)
                paths.append(f"{name} {intervention} {line}\n")
            if intervention == "whole":
                assert won == held[name]
            row = [
                name,
                intervention,
                int((con & (a != scores[name])).sum()),
                int((ok & con).sum()),
                int((ok & ~base).sum()),
                int((base & ~ok).sum()),
                *grouped(ok.astype(int) - base, con, groups),
                len(won),
                len(won - held[name]),
                len(held[name] - won),
            ]
            print(row, flush=True)
            rows.append(row)
            decisions.append(f"{name} {intervention} " + "".join(map(str, a)) + "\n")
    save(root / "counterfactuals.txt", "".join(decisions))
    save(root / "counterproofs.txt", "".join(paths))
    table(
        "impact",
        "model intervention changed optimal gained lost delta low high guaranteed strategies_gained strategies_lost",
        rows,
    )


if __name__ == "__main__":
    main()
