"""Evaluate the eight fixed autonomous controls on pre-existing six-ply starts."""

import numpy as np
from privileged_data import save, key
from represent2_factorial import match, folder
from represent2_renewal_exam import read
from represent2_depth import root, lab
from represent2_exam import FixedArena
from represent2_scores import table
from represent2_report import ci, ref


def run():
    _, roster = read()
    folder.mkdir(exist_ok=True)
    starts = (root / "openings.txt").read_text().splitlines()
    known = {
        key(r.split()[1])
        for p in [
            lab / "coverage/full.txt",
            lab / "renewal/307120-1024.txt",
            lab / "examples.txt",
        ]
        for r in p.read_text().splitlines()
    }
    assert not known.intersection(map(key, starts))
    keys = set(map(key, starts))
    for s in (lab / "renewal/307120.games").read_text().splitlines():
        assert key(s[:6]) not in keys
    archive = {
        r.split()[2]: r for r in (root / "games-arena.txt").read_text().splitlines()
    }

    def prior(k):
        return np.array(ref["score"]([2 - int(c) for c in archive[k].split()[7]]))

    def clean(r):
        return (
            np.array(
                [
                    not any(key(s[:j]) in known for j in range(6, len(s)))
                    for s in r.split()[8:]
                ]
            )
            .reshape(-1, 2)
            .all(1)
        )

    anchor = prior("rule")
    base = clean(archive["rule"])
    points = {"direct-plain": prior("frozen-direct")}
    matches = []
    scores = []
    arena = FixedArena()
    for k, spec in roster.items():
        if k == "direct-plain":
            continue
        x, text = match(k, arena, spec, starts, {})
        points[k] = x
        matches.append(text + "\n")
        ok = base & clean(text)
        before = points[k.split("-")[0] + "-plain"]
        outcomes = text.split()[7]
        scores.append(
            [
                k,
                *[outcomes.count(c) for c in "012"],
                *ci(x),
                *ci(x - anchor),
                *ci(x - before),
                ok.sum(),
                *ci((x - anchor)[ok]),
            ]
        )
        print(scores[-1], flush=True)
    arena.close()
    save(root / "bridge-games.txt", "".join(matches))
    table(
        "bridge",
        "name wins draws losses pct low high vs_rule rule_lo rule_hi vs_plain plain_lo plain_hi clean_n clean_delta clean_lo clean_hi",
        scores,
    )
    table(
        "bridge-pairs",
        "opening " + " ".join(points),
        [[s, *[v[j] for v in points.values()]] for j, s in enumerate(starts)],
    )


if __name__ == "__main__":
    run()
