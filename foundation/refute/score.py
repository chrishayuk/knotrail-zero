"""Post-freeze accounting. No scoring result enters the learner."""

from paths import out, load, objective, digest
from players import write, vote, old
from certify_path import scope, POLICY
import numpy as np


def interval(v):
    # Shared board is the unit, one paired effect averaged across the three fits.
    levels, freq = np.unique(v.sum(axis=1), return_counts=True)
    draws = np.random.default_rng(920700).multinomial(len(v), freq / len(v), 20000)
    return dict(
        counts=v.sum(axis=0).tolist(),
        mean=round(float(v.sum() / 3), 3),
        ci=np.quantile(draws @ levels / 3, [0.025, 0.975]).round(3).tolist(),
    )


def accounting(rows, fits):
    a = np.array([r["proofs"][0][0] for r in rows])[:, None]
    b = np.array([r["proofs"][1][0] for r in rows])[:, None]
    assert all(r["binding"] == scope(tuple(bytes.fromhex(r["root"]))) for r in rows)
    scores = {}
    ledger = {}
    costs = {}

    def add(name, arm, detected=None, expense=None):
        v = np.where(arm == 0, a, b)
        if detected is not None:
            assert not ((a == 1) & (detected > 0)).any()
            assert not ((v < a) | (arm > detected)).any()
            costs[name] = detected, expense
        ledger[name] = ["".join("AB"[k] for k in row) for row in arm.tolist()]
        scores[name] = v

    add("A", np.zeros((len(rows), 3), dtype=int))
    add("B", np.ones((len(rows), 3), dtype=int))
    add("root", np.array([[vote(f["root"], r["x"]) for f in fits] for r in rows]))
    scores["compiled"] = np.array([[v for v, _ in r["proofs"][2:]] for r in rows])
    for k in (1, 2, 4):
        for label in ("random", "learned", "value"):
            if label == "value" and k != 1:
                continue

            def evidence(r, h):
                attempts = (
                    r["strong"]
                    if label == "value"
                    else r["probes"][h + 1 if label == "learned" else 0][:k]
                )
                refuted = any(a[0] <= 0 for a, _ in attempts)
                accepted = any(
                    a[0] <= 0 and b is not None and b[0] == 1 for a, b in attempts
                )
                expense = sum(1 + int(b is not None) for _, b in attempts)
                return int(accepted), int(refuted), expense

            tensor = np.array([[evidence(r, h) for h in range(3)] for r in rows])
            add(label + str(k), *np.moveaxis(tensor, -1, 0))
    rolls = np.array([[[x[0], y[0]] for x, y in r["eight"]] for r in rows])
    diff = rolls[:, :, 1] - rolls[:, :, 0]

    def expand(x):
        return np.repeat(x.astype(int)[:, None], 3, axis=1)

    add(
        "strict8",
        expand(diff.sum(axis=1) > 0),
        expand((rolls[:, :, 0] <= 0).any(axis=1)),
        expand(np.full(len(rows), 16)),
    )
    if len(rows) == 3:
        return {k: y.T.tolist() for k, y in scores.items()}, ledger
    result = {}
    for name, y in scores.items():
        record = dict(
            wins=y.sum(axis=0).tolist(),
            gained=(y > a).sum(axis=0).tolist(),
            lost=(y < a).sum(axis=0).tolist(),
            net=interval(y - a),
            outside=(y > np.maximum(a, b)).sum(axis=0).tolist(),
        )
        if name in costs:
            found, work = costs[name]
            record.update(
                refuted=found.sum(axis=0).tolist(),
                rollouts=work.sum(axis=0).tolist(),
                switches=[sum(r[i] == "B" for r in ledger[name]) for i in range(3)],
            )
        if name.startswith("learned"):
            control = "random" + name[-1]
            record.update(
                extra_refutations=interval(costs[name][0] - costs[control][0]),
                extra_wins=interval(y - scores[control]),
            )
        result[name] = record
    return result, ledger


if __name__ == "__main__":
    fits = load(out / "frozen.json")
    steps = load(old / "o0-net.json")["steps"]
    meta = dict(
        adapter=POLICY,
        objective=objective,
        protocol=digest(open("foundation/refute/PROTOCOL.md").read()),
        revision=[steps[i]["revision"] for i in (7, 9)],
        models=digest(fits),
        retained=["A", "B"],
        commit="root through termination",
        arms="one letter per history, A and B refer to proof entries 0 and 1",
    )
    reports = {}
    for name in ("first", "second", "diagnostic"):
        rows = load(out / f"{name}.gz")
        report, actions = accounting(rows, fits)
        reports[name] = report
        write(
            out / f"{name}-ledger.gz",
            dict(meta=meta, panel=digest(rows), actions=actions),
        )
        print(name, report["learned1"])
    write(out / "report.json", reports)
