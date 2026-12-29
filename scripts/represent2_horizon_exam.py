"""Post-hoc use only. No feedback from this audit into either training track."""

import json
import numpy as np
from represent2_depth import root, lab
from represent2_impact import act
from represent2_scores import table
from represent2_eight import entrants
from represent_models import check
from privileged_data import save


def assess():
    check(root / "players.sha256")
    check(root / "horizon.sha256")
    extras, aliases = entrants()
    spec = json.loads((root / "roster.json").read_text())["spec"]
    spec.update(extras)
    cache = {}
    actions = []
    traces = []
    panel = [r.split() for r in (lab / "outcomes.txt").read_text().splitlines()]
    ids = {s: i for i, (s, v) in enumerate(panel)}
    y = np.array([["XLDW".index(c) for c in v] for s, v in panel])
    best = y.max(1)
    con = ((y > 0) & (y < best[:, None])).any(1)

    def infer(name):
        if name not in cache:
            rows = [
                r.split()
                for r in (lab / "verify-self-307051.txt").read_text().splitlines()
            ]
            states = [s for _, s, _, _, _ in rows]
            choices = np.array(list(map(int, act("play", spec[name], list(ids)))))
            assert len(choices) == len(ids) == len(panel)
            selected = y[np.arange(len(choices)), choices]
            assert min(selected) > 0
            wins = set()
            for line, s in zip(act("verify", spec[name], states), states, strict=True):
                pos, flag, calls, witness = line.split()
                assert pos == s and flag in ("W", "F")
                if flag == "W":
                    wins.add(s)
                traces.append(f"{name} {line}\n")
            if name.startswith("self-"):
                prior = {
                    s
                    for _, s, flag, _, _ in map(
                        str.split, (lab / f"verify-{name}.txt").read_text().splitlines()
                    )
                    if flag == "W"
                }
                assert prior == wins
            actions.append(f"{name} " + "".join(map(str, choices)) + "\n")
            cache[name] = (choices, selected == best, wins)
        return cache[name]

    rows = []
    for name, identity in aliases.items():
        control = "self-" + name[1:].split("-")[0]
        a, z, old = infer(control)
        b, w, new = infer(identity)
        n = sum(a[ids[k]] == b[ids[k]] for k in new - old)
        row = [
            name,
            identity,
            con.sum(),
            (z & con).sum(),
            (w & con).sum(),
            (w & ~z).sum(),
            (z & ~w).sum(),
            len(old),
            len(new),
            len(new - old),
            len(old - new),
            n,
        ]
        print(row, flush=True)
        rows.append(row)
    table(
        "horizon-proof",
        "name equivalent consequential base_correct correct gained lost old_wins wins added dropped same_first_added",
        rows,
    )
    save(root / "horizon-moves.txt", "".join(actions))
    save(root / "horizon-proofs.txt", "".join(traces))


if __name__ == "__main__":
    assess()
