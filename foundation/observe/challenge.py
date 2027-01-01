"""Score investigation on independent panels, varying overlap in opponent replies."""

from lab import g, out, load, offers
from foundation.observe.investigation import avg, readouts
from foundation.observe.qualify import top, intervals
from foundation.observe.learn import attrs, predict, freeze
from world import moves, replay, advance
import numpy as np


def split(z, arm):
    paths = [bytes.fromhex(p) for p, v in z[5][18 + arm :: 2]]
    assert len(paths) == 8
    b = replay("o", bytes.fromhex(z[0]))
    for j, m in enumerate(paths[0]):
        if j % 2 and len(moves("o", b)) > 1:
            replies = [p[j] for p in paths]
            assert all(v in moves("o", b) for v in replies)
            assert set(replies[:4]).isdisjoint(replies[4:])
            return replies
        assert all(p[j] == m for p in paths)
        b = advance("o", b, m)
    return []


def challenge(panel):
    models = g.load(out / "investigation.json")
    assert g.digest(models) == g.load(out / "confirm.json")[
        "models"
    ] and freeze() == g.load(out / "freeze.json")
    gates = [g.load(out / f"model{h}.json")["gates"]["learned"] for h in range(8)]
    events = list(offers(panel))
    used = [
        (j, seat, z)
        for j, seat, z in events
        if all([split(z, arm) for arm in range(2)])
    ]
    result = dict(offers=len(events), eligible=len(used))
    effects = {}
    for name, start in [("ordinary", 2), ("split", 18)]:
        batches = np.array([j // 16 for j, _, _ in used])
        test = [z[5][start + 8 : start + 16] for _, _, z in used]
        diff = np.array([avg(p) for p in test])
        costs = np.array(
            [
                sum(len(bytes.fromhex(p)) - 1 for p, v in z[5][start : start + 8])
                for _, _, z in used
            ]
        )
        before = np.array([[v for _, v in p[::2]] for p in test])
        after = np.array([[v for _, v in p[1::2]] for p in test])
        early = [z[5][start : start + 8] for _, _, z in used]
        first = np.array([avg(p) for p in early])
        scores = {"uniform": np.zeros(len(diff)), "investigate": first, "oracle": diff}
        trials = []
        for model, gate in zip(models, gates):
            estimates, grant = np.array([predict(model, readouts(p)) for p in early]).T
            raw, permission = np.array(
                [predict(gate, attrs(z[:5], gate["program"])) for _, _, z in used]
            ).T
            ranks = dict(scores, learn=estimates, features=raw)
            weights = {k: np.zeros(len(diff)) for k in ranks}
            for j in range(32):
                mask = batches == j
                for k, v in ranks.items():
                    weights[k][mask] = top(v[mask], (mask.sum() + 2) // 4)
            weights.update(
                live=grant, static=permission, positive=(first > 0).astype(float)
            )

            def trial(w):
                k = np.bincount(batches, weights=w, minlength=32)
                uniform = k[batches] / np.bincount(batches)[batches]

                def score(v):
                    return (100 * np.bincount(batches, weights=v * diff) / 32).tolist()

                return dict(
                    grants=w.sum(),
                    gain=score(w),
                    adv=score(w - uniform),
                    better=w @ (diff > 0),
                    worse=w @ (diff < 0),
                    neutral=w @ (diff == 0),
                    new=w @ ((before != 1) & (after == 1)).mean(1),
                    lost=w @ ((before == 1) & (after < 1)).mean(1),
                )

            trials.append({k: trial(w) for k, w in weights.items()})
        summary = {}
        for k in trials[0]:
            summary[k] = {
                a: (
                    intervals(np.array([r[k][a] for r in trials]))
                    if a in ("gain", "adv")
                    else float(np.mean([r[k][a] for r in trials]))
                )
                for a in trials[0][k]
            }
        effects[name] = np.array([r["investigate"]["adv"] for r in trials])
        result[name] = dict(
            corr=float(np.corrcoef(first, diff)[0, 1]),
            rollout_plies=float(costs.mean()),
            summary=summary,
        )
    result["ordinary_minus_split"] = intervals(effects["ordinary"] - effects["split"])
    return result


if __name__ == "__main__":
    r = challenge(load("confirm", 0) + load("confirm", 1))
    g.write(out / "challenge.json", r)
    for name in ("ordinary", "split"):
        print(name, r[name]["summary"]["investigate"]["adv"]["batches"])
