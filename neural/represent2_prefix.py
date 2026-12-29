"""Assessment-only hybrid controls. No export, learning, or input to a Zero fit."""

import io
import json

import numpy as np
from privileged_data import save
from represent2_depth import root
from represent2_exam import (
    config,
    agent,
    populations,
    proof_cases,
    verify,
    challenge,
    FixedArena,
)
from represent2_filter import filtered
from represent2_report import ref, source, ci, grouped
from represent2_scores import table


def override(spec, seq, fallback):
    if not seq:
        return []
    allowed, _, active, _ = filtered(seq, spec, fallback)
    return np.where(active, allowed.argmax(1), fallback).tolist()


class Control:
    n = micros = 0

    def __init__(self, cfg, base, spec):
        self.policy = agent(cfg, base)
        self.spec = spec
        self.name = base + "-prefix"

    def choices(self, lines, ids):
        return override(self.spec, lines, self.policy.choices(lines, ids))

    def close(self):
        self.policy.close()


def run():
    cfg = config()
    spec = cfg["spec"]["primary"].copy()
    spec[1] = json.loads((root / "design.json").read_text())["command"][4]
    data = populations()
    seq = data["public"] + data["fresh"]
    p = len(data["public"])
    lines = [s for s, v in seq]
    old = len(data["held"])
    prior = {
        name: list(map(int, text[old : old + len(seq)]))
        for name, text in map(
            str.split, (root / "decisions.txt").read_text().splitlines()
        )
    }
    assert override(spec, lines, prior["ungated"]) == prior["primary"]
    y = np.array([["XLDW".index(c) for c in v] for s, v in seq])
    best = y.max(1)
    con = ((y > 0) & (y < best[:, None])).any(1)
    j = np.arange(len(seq))
    group = np.array([int(i) for i, f, s in source()])

    def classify(a):
        assert (y[j, a] > 0).all()
        return (y[j, a] == best).astype(int)

    z = classify(prior["primary"])
    starts = (root / "openings.txt").read_text().splitlines()
    cases = proof_cases()
    results = {
        k: np.array(ref["score"]([2 - int(c) for c in bits]))
        for _, _, k, _, _, _, _, bits, *_ in map(
            str.split, (root / "games-arena.txt").read_text().splitlines()
        )
    }
    proof = list(map(str.split, (root / "proofs.txt").read_text().splitlines()))
    arena = FixedArena()
    rows, matches, proofs, moves = [], [], [], []
    for base in ("net-307011", "net-reflection"):
        c = Control(cfg, base, spec)
        a = c.choices(lines, range(len(lines)))
        assert a == override(spec, lines, prior[base])
        moves.append(c.name + " " + "".join(map(str, a)) + "\n")
        correct = classify(a)
        before = classify(prior[base])
        assert np.all(correct >= before)
        earlier = {s for k, s, w, *_ in proof if k == base and w == "W"}
        wins = set()
        for s, w, n, path in verify(c, cases):
            if w == "W":
                wins.add(s)
            else:
                assert (
                    w == "F"
                    and path.startswith(s)
                    and ref["winner"](path) != len(s) % 2
                )
            proofs.append(f"{c.name} {s} {w} {n} {path}\n")
        assert earlier <= wins
        output = io.StringIO()
        challenge(arena, c, starts, output)
        matches.append(output.getvalue())
        bits, *games = matches[-1].split()[7:]
        x = np.array(
            ref["score"](
                [
                    ref["check_game"](i, s, int(q), starts)
                    for i, (s, q) in enumerate(zip(games, bits, strict=True))
                ]
            )
        )
        rows.append(
            [
                c.name,
                *ci(x),
                *ci(x - results[base]),
                *ci(x - results["primary"]),
                int(correct[:p].sum()),
                100 * correct[:p].mean(),
                int(correct[p:][con[p:]].sum()),
                *grouped(correct[p:], con[p:], group),
                *grouped((correct - z)[p:], con[p:], group),
                len(wins),
                len(wins - earlier),
                len(earlier - wins),
            ]
        )
        print(rows[-1], flush=True)
    arena.close()
    table(
        "prefix",
        "name pct low high vs_base base_lo base_hi vs_primary primary_lo primary_hi public_correct public_pct fresh_correct fresh_pct fresh_lo fresh_hi fresh_vs_primary fresh_diff_lo fresh_diff_hi guaranteed added lost",
        rows,
    )
    for k, t in [("games", matches), ("moves", moves), ("proofs", proofs)]:
        save(root / f"prefix-{k}.txt", "".join(t))


if __name__ == "__main__":
    run()
