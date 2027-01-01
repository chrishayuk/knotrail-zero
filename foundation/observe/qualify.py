"""Score sealed gates offline. Only analysis and hindsight see outcomes."""

from lab import out, g, offers, gains, load
from foundation.observe.learn import freeze, attrs, local, teaching, predict, methods
from foundation.observe.stability import compare
import numpy as np


def top(v, k):
    a = np.array(v)
    if k == 0:
        return np.zeros_like(a, dtype=float)
    cut = sorted(v, reverse=True)[k - 1]
    strict = a > cut
    equal = a == cut
    w = strict + equal * ((k - strict.sum()) / equal.sum())
    assert abs(sum(w) - k) < 1e-9
    return w


def score_inputs(model, h, zs):
    # z here ends before terminal paths
    rank = {"random_rate": np.zeros(len(zs)), "gap": np.array([-z[3][0] for z in zs])}
    grants = {}
    for name, gate in model["gates"].items():
        x = np.array([attrs(z, gate["program"]) for z in zs])
        vals = [predict(gate, bits) for bits in x]
        rank[name], grants[name] = np.array(vals).T
        if name in ("learned", "sham"):
            rec = teaching(h, name)[2]
            observed = np.array([r["attrs"] for r in rec])
            reward = np.array([r["gain"] for r in rec])
            overlap = x @ observed.T
            distance = x.sum(1)[:, None] + observed.sum(1) - 2 * overlap
            weight = np.exp(-distance / 2)
            rank[name + "_near"] = (weight @ reward) / weight.sum(axis=1)
        if name == "learned":
            for k, (bias, w) in model["slopes"].items():
                mat = np.array([local(z) for z in zs]) if k == "local" else x
                rank[k] = mat @ w + bias
    return {k: np.round(v, 12) for k, v in rank.items()}, grants


def intervals(a):
    def describe(x, t):
        delta = x.std(ddof=1) * t / np.sqrt(len(x))
        return list(map(float, [x.mean(), x.mean() - delta, x.mean() + delta]))

    return dict(
        batches=describe(a.mean(0), 2.039513),
        histories=describe(a.mean(1), 2.364624),
        panels=a.reshape(8, 2, 16).mean((0, 2)).tolist(),
        fits=a.mean(1).tolist(),
    )


def report(panel):
    examples = list(offers(panel))
    x = [z[:5] for _, _, z in examples]
    batches = np.array([i // 16 for i, _, _ in examples])
    outcomes = np.array([gains(z) for _, _, z in examples])
    a = np.array([[v for path, v in z[5][::2]] for _, _, z in examples])
    b = a + 2 * outcomes
    y = outcomes[:, 1:].mean(1)
    half = outcomes[:, 1:5].mean(1)
    since = outcomes[:, 5:].mean(1)
    first = outcomes[:, 0]
    wins = sum(
        (z[5][0][1] if len(z) > 2 else z[1]) == 1 for _, _, pair in panel for z in pair
    )
    assert all(
        sum(z[5][0][1] if len(z) > 2 else z[1] for z in pair) == 0
        for _, _, pair in panel
    )

    def calc(w):
        def packed(diff):
            return (
                np.bincount(batches, weights=w * diff, minlength=32) * 100 / 32
            ).tolist()

        def count(mask):
            return float(w @ mask.astype(float))

        return dict(
            grants=float(w.sum()),
            gain=packed(y),
            det=packed(first),
            later=packed(since),
            better=count(y > 0),
            worse=count(y < 0),
            equal=count(y == 0),
            won=count((a[:, 0] != 1) & (b[:, 0] == 1)),
            lost=count((a[:, 0] == 1) & (b[:, 0] != 1)),
            tape_repairs=count(((a[:, 1:] != 1) & (b[:, 1:] == 1)).mean(1)),
            tape_losses=count(((a[:, 1:] == 1) & (b[:, 1:] != 1)).mean(1)),
        )

    records = []
    for h in range(8):
        model = g.load(out / f"model{h}.json")
        rank, grant = score_inputs(model, h, x)
        rank.update(oracle=y, investigate=half, perfect_A=first)
        weights = {name: np.zeros(len(x)) for name in rank}
        for j in range(32):
            mask = batches == j
            k = (mask.sum() + 2) // 4
            for name, v in rank.items():
                weights[name][mask] = top(v[mask], k)
            for name, v in grant.items():
                k2 = int(v[mask].sum())
                weights.setdefault("uniform_" + name, np.zeros(len(x)))[mask] = (
                    k2 / mask.sum()
                )
        weights.update({"online_" + k: v for k, v in grant.items()})
        weights["all"] = np.ones(len(x))
        rec = {k: calc(v) for k, v in weights.items()}
        records.append(rec)
    summary = {}

    def get(name, k):
        return np.array([r[name][k] for r in records])

    for name in records[0]:
        ref = "uniform_" + name[7:] if name.startswith("online_") else "random_rate"
        res = {
            k: float(get(name, k).mean())
            for k in records[0][name]
            if k not in ("gain", "det", "later")
        }
        res["retention"] = 100 * (1 - res["lost"] / wins)
        for k in ("gain", "det", "later"):
            res[k] = intervals(get(name, k))
            res[k + "_vs_random"] = intervals(get(name, k) - get(ref, k))
        summary[name] = res
    comparisons = {
        m: intervals(get("learned", "gain") - get(m, "gain"))
        for m in methods + ("local", "gap", "ridge", "learned_near")
    }
    return dict(
        offers=len(x),
        games=2 * len(panel),
        prior_wins=wins,
        opportunity=[int(sum(y > 0)), int(sum(y < 0))],
        summary=summary,
        comparisons=comparisons,
    ), records


def run():
    assert freeze() == g.load(out / "freeze.json")
    panel = load("exam", 8) + load("exam", 9)
    r, rows = report(panel)
    g.write(out / "receipts.gz", rows)
    g.write(out / "report.json", r)
    g.write(out / "fresh_stability.json", compare(panel))
    print(r["summary"]["learned"]["gain_vs_random"])


if __name__ == "__main__":
    run()
