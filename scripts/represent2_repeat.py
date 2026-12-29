"""Separate reproduction of the primary protocol, with no copy of the new fits."""

import io
import json
from pathlib import Path
import sys
import torch

from privileged_data import save, solve, digest
from represent2_depth import lab, root
from represent2_mine import samples, run
from represent2_fit import Arm, trial
from represent2_panel import collect
from represent2_exam import (
    Diagnostic,
    populations,
    proof_cases,
    verify,
    FixedArena,
    Player,
    challenge,
)
from represent2_rules import gate


def main(origin):
    torch.set_num_threads(1)

    def same(file):
        h = digest(file)
        assert h == digest(origin / file), file
        print(h, file, flush=True)

    same(lab / "examples.txt")
    observations = list(samples().values())
    run("full", observations)
    same(root / "mine-full.csv")
    name = "large-six"
    command = Arm("spread", size=512, order=6, passes=8).command(name)
    trial(name, command)
    rule = gate("spread", 0)
    spec = [str(lab / "large-six.diag.initial"), "share", str(lab / (rule + ".rules"))]
    for s in spec[::2]:
        same(Path(s))
    same(lab / "large-six.diag")
    assert (
        spec
        == json.loads((origin / root / "roster.json").read_text())["spec"]["primary"]
    )
    # New trajectories and exact evaluations, after the refit.
    collect()
    same(root / "examination.sha256")
    seq = [s.split()[-1] for s in (lab / "fresh.txt").read_text().splitlines()]
    save(
        lab / "outcomes.txt",
        "".join(solve(seq[i : i + 256]) for i in range(0, len(seq), 256)),
    )
    same(lab / "outcomes.txt")
    p = Diagnostic("primary", spec)
    lines = [s for values in populations().values() for s, v in values]
    moves = p.choices(lines, range(len(lines)))
    reference = next(
        line.split()[1]
        for line in (origin / root / "decisions.txt").read_text().splitlines()
        if line.startswith("primary ")
    )
    assert "".join(map(str, moves)) == reference
    print("matched decisions", len(moves), flush=True)
    rows = verify(p, proof_cases())
    file = lab / "verify-primary.txt"
    save(file, "".join(f"primary {s} {flag} {n} {path}\n" for s, flag, n, path in rows))
    same(file)
    p.close()
    for key, a in [("arena", FixedArena()), ("mcts", Player("mcts", 100))]:
        out = io.StringIO()
        # challenge closes its second player after each competition.
        challenge(
            a,
            Diagnostic("primary", spec),
            (root / "openings.txt").read_text().splitlines(),
            out,
        )
        a.close()
        file = lab / f"games-{key}-primary.txt"
        save(file, out.getvalue())
        same(file)
    print("matched primary from source through both match files", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
