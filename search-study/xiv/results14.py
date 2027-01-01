"""Paired contrasts. The three held histories are never treated as 27 independent fits."""

import random
import numpy as np
from statistics import mean
from qualify14 import tasks
from common14 import out, read, put, cpu, receipt, held
from results13 import stats

names = read(out / "lock.json")["names"]


def ci(x):
    mu = float(np.mean(x))
    w = 1.965 * float(np.std(x, ddof=1)) / len(x) ** 0.5
    return [mu, mu - w, mu + w]


def rank(ch, seed):
    z = [(r[2][1] - r[1][1]) / 2 for r in ch["proof"]]
    n = len(z)
    order = list(range(n))
    random.Random(seed).shuffle(order)
    vals = {}
    estimates = {}
    yy = np.asarray(z)
    sample = np.random.default_rng(seed).integers(0, n, (4000, n))
    null = yy[sample].sum(axis=1) * 0.5
    for tag, j in [
        ("expanded", 7),
        ("ranks", 5),
        ("local", 6),
        ("xiii", 8),
        ("fit1", 16),
        ("fit2", 17),
        ("fit3", 18),
    ]:
        perm = sorted(order, key=lambda i: -ch["trace"][i][2][j])
        v = stats(z, set(perm[: n // 2]))
        if tag in ("expanded", "local", "ranks"):
            top = np.partition(np.argsort(perm)[sample], n // 2 - 1, axis=1)[
                :, : n // 2
            ]
            est = (yy[perm][top].sum(axis=1) - null) * 100 / n
            v["interval"] = np.quantile(est, [0.025, 0.975]).tolist()
            estimates[tag] = est
        vals[tag] = v
    return vals, estimates


def report(data, seed):
    ch = data["challenge"]
    z = [(r[2][1] - r[1][1]) / 2 for r in ch["proof"]]
    ranking, estimates = rank(ch, seed)
    roots = data["roots"]["proof"]
    games = data["games"]["scores"]
    wins = lambda j: {i for i, r in enumerate(roots) if r[j + 1][2]}
    base = wins(0)
    full = wins(1)
    policies = {}
    for j, key in enumerate(names):
        keep = {i for i, r in enumerate(ch["proof"]) if r[1 + j][0] == r[2][0]}
        result = stats(z, keep)
        actual = sum((r[1 + j][1] - r[1][1]) / 2 for r in ch["proof"])
        third = sum(r[1 + j][0] not in (r[1][0], r[2][0]) for r in ch["proof"])
        if not third:
            assert actual == result["value"]
        w = wins(j)
        gained = w - base
        lost = base - w
        score = ci([25 * r[j] for r in games])
        net = len(gained) - len(lost)
        ok = net > 0 and score[1] > 50
        policies[key] = dict(
            challenge=result,
            actual=actual,
            third=third,
            added=sorted(gained),
            lost=sorted(lost),
            kept=len(gained & full),
            prevented=len((base - full) - lost),
            score=score,
            controlled=ok and 200 * len(lost) <= len(base),
            strict=ok and not lost,
        )
    return (
        dict(
            rank=ranking,
            policies=policies,
            initial=len(base),
            displaced=sum(r[1][0] != r[2][0] for r in roots),
        ),
        estimates,
    )


def summarize(group, boot):
    def avg(key):
        return {
            str(s): mean(key(v) for k, v in group.items() if k.startswith(f"{s}-"))
            for s in held
        }

    def total(key):
        return sum(key(v) for v in group.values())

    counts = [sum(k.startswith(f"{s}-") for k in group) for s in held]
    assert len(set(counts)) == 1

    def sample(tag):
        return np.mean([boot[k][tag] for k in group], axis=0)

    ranking = {}
    for tag in next(iter(group.values()))["rank"]:
        hist = avg(lambda v: v["rank"][tag]["uplift"])
        row = dict(
            histories=hist,
            mean=mean(hist.values()),
            positive=total(lambda v: v["rank"][tag]["uplift"] > 0),
        )
        for f in [
            "retained",
            "prevented",
            "value",
            "uniform",
            "best",
            "benefits",
            "harms",
        ]:
            row[f] = total(lambda v: v["rank"][tag][f])
        if tag in ["expanded", "ranks", "local"]:
            row["interval"] = np.quantile(sample(tag), [0.025, 0.975]).tolist()
            row["expanded_minus"] = np.quantile(
                sample("expanded") - sample(tag), [0.025, 0.975]
            ).tolist()
        ranking[tag] = row
    policies = {}
    for name in names:

        def p(v):
            return v["policies"][name]

        hist = avg(lambda v: p(v)["score"][0])
        v = dict(
            score=mean(hist.values()),
            histories=hist,
            added=total(lambda v: len(p(v)["added"])),
            lost=total(lambda v: len(p(v)["lost"])),
        )
        for f in ["actual", "third", "controlled", "strict", "kept", "prevented"]:
            v[f] = total(lambda v: p(v)[f])
        for f in ["k", "retained", "prevented", "uniform"]:
            v["first_" + f] = total(lambda v: p(v)["challenge"][f])
        policies[name] = v
    return dict(
        initial=total(lambda v: v["initial"]),
        changed=total(lambda v: v["displaced"]),
        rank=ranking,
        policies=policies,
    )


def main():
    t = cpu()
    summaries = {}
    details = {}
    boot = {}
    for key, i, seed in tasks():
        name = f"{key}-{i}"
        details[name], boot[name] = report(read(out / f"{name}.gz"), seed + 10000000)
    for task in ["add", "restore"]:
        for i in range(2):
            subset = {
                k: v
                for k, v in details.items()
                if f"-{task}-" in k and k.endswith(f"-{i}")
            }
            summ = summarize(subset, boot)
            summaries[f"{task}-{i}"] = summ
            print(
                task,
                i,
                summ["rank"]["expanded"],
                summ["policies"]["expanded"],
                flush=True,
            )
    put(out / "details.gz", details)
    put(out / "summary.json", summaries)
    receipt("analysis", t)


if __name__ == "__main__":
    main()
