"""Compare all readouts at the same archived continuation, with the same prefix."""

import json
import numpy as np
from common import out, use, table, read
from learn import Model, Context
from forecast import Plan
from tournament import decode
from compare import interval


def sample(k):
    panel = {}
    for batch in ["games", "repeat30"]:
        for line in read(use / f"results/{batch}-{k}.gz"):
            if line.startswith("game,"):
                _, j, a, s, z, path = line.split(",")
                if a == "1":
                    panel[int(j), int(s), 0] = path
    from routes import replay_inputs

    states_raw = replay_inputs(panel, k, f"wdl-{k}.gz", {0})
    model = Model(f"fit-{k}")
    w = np.array(json.loads((out / f"plan-{k}.json").read_text())["readout"])
    for (j, seat, _, t, a, f, wdl), line in states_raw:
        if t < 18 or a == 64:
            mem = Context()
            plan = Plan(k)
        if a == 64:
            if wdl is not None:
                assert wdl[64] == 1
                yield [k, j, seat, t, 1, 0, *([0.0] * 6)]
            continue
        ms, z = decode(line)
        pred, frame, gate = model.decide(mem, ms, z, f)
        assert a in ms[pred[0] == pred[0].max()]
        if wdl is not None:
            assert sorted(wdl) == ms.tolist()
            bad = np.array([wdl[m] < 1 for m in ms])
            proposed = pred[1] + plan.inputs(ms, z, f, pred[1]) @ w
            yield [
                k,
                j,
                seat,
                t,
                len(ms),
                int(gate),
                int(wdl[a] < 1),
                *[bad[v == v.max()].mean() for v in (*pred[1:5], proposed)],
            ]
        mem.advance(a, frame)
        plan.save(ms, z, f, a)


def main():
    rows = [row for k in range(3) for row in sample(k)]
    arms = "parent board carry slow gated plan".split()
    table("matched.csv", "k j seat ply choices trusted " + " ".join(arms), rows)
    z = np.array(rows)
    assert len(z) == 5144 and z[:, 6].sum() == 153
    # Cluster over opening pairs and all three fixed histories.
    roots = np.unique(z[:, 1])
    assert len(roots) == 320
    result = []
    for i, name in enumerate(arms):
        x = z[:, i + 6]
        delta = x - z[:, 7]
        cluster = [
            100 * delta[z[:, 1] == key].sum() * len(roots) / len(z) for key in roots
        ]
        result.append(
            [
                name,
                x.sum(),
                x[z[:, 6] > 0].sum(),
                x[z[:, 6] == 0].sum(),
                (-delta).clip(0).sum(),
                delta.clip(0).sum(),
                *interval(cluster),
            ]
        )
    table(
        "matched_totals.csv",
        "arm total remains introduced repaired_vs_board spoiled_vs_board difference lo hi",
        result,
    )
    print(result, flush=True)


if __name__ == "__main__":
    main()
