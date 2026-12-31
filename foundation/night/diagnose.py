"""Frozen readout. The alarms and confidence rankings never read proof labels."""

from qualification import (
    load,
    write,
    lab,
    check_seal,
    frozen,
    candidate,
    digest,
    canonical,
)
from learners import teach
from world import new, advance, context, names
from statistics import mean, stdev
from collections import defaultdict


def alarms(g, h, rows):
    confidence = defaultdict(list)
    for r in teach(g, h, "incremental")["discovery"]["rows"]:
        failed = min(r["outcomes"][::2]) <= 0
        confidence[r["features"][1]].append(failed)
        confidence[None].append(failed)
    scores = {}
    ids = []
    model = load(frozen(g, h, "refute"))["programs"][-1]
    for i, r in enumerate(rows):
        x = r["features"]
        if x is not None:
            if candidate(model, x):
                ids.append(i)
            assert candidate(model, x) == candidate(canonical(model), x)
            scores[i] = mean(confidence.get(x[1], confidence[None]))
    order = sorted(scores, key=lambda i: (-scores[i], digest(rows[i]["path"])))
    return dict(
        alarm=ids,
        confidence=sorted(order[: len(ids)]),
        threshold=sorted(i for i in scores if scores[i] >= 0.5),
        all=sorted(order),
        flat=[],
    )


def ratio(num, den):
    return num / den if den else None


def readout(rows, selected):
    eligible = {i for i, r in enumerate(rows) if r["features"] is not None}
    total = len(eligible)

    def subset(key):
        return {i for i in eligible if rows[i][key]}

    a = subset("a")
    b = subset("b")
    first = subset("first")
    failed = eligible - a
    available = b - a
    harmful = a - b
    probe = subset("strict") - a
    query = subset("switch")
    assert not query & a and probe == query & b
    assert set(selected) <= eligible
    k = len(selected)
    ids = set(selected)
    tp = len(failed & ids)
    fp = len(ids & a)
    recall = ratio(tp, len(failed))
    specificity = ratio(len(a) - fp, len(a))
    return dict(
        n=total,
        alarms=k,
        failed=len(failed),
        tp=tp,
        fp=fp,
        accuracy=(tp + len(a) - fp) / total,
        precision=ratio(tp, k),
        recall=recall,
        specificity=specificity,
        balanced=(
            (recall + specificity) / 2
            if recall is not None and specificity is not None
            else None
        ),
        useful=len(available),
        harmful=len(harmful),
        gain=len(ids & available),
        loss=len(ids & harmful),
        first_gain=len(ids & (first - a)),
        first_loss=len(ids & (a - first)),
        safe_available=len(probe),
        safe_gain=len(ids & probe),
        switches=len(query & ids),
        lines=12 * k,
        random_tp=k * len(failed) / total,
        random_gain=k * len(available) / total,
        random_loss=k * len(harmful) / total,
        random_safe=k * len(probe) / total,
    )


def panel(label):
    g = label[0]
    source = load(lab / f"{label}-panel.json")
    out = load(lab / f"{label}-outcomes.gz")
    rows = []
    proofs = [
        load(lab / (g + "-" + digest([model, source["ends"]]) + ".proof.gz"))
        for model in (dict(game=names[g], entries=[]), None)
    ]

    for i, (path, y) in enumerate(zip(source["ends"], out["probes"], strict=True)):
        p = tuple(path)
        actions = [bytes.fromhex(records[i][1])[0] for records in proofs]
        b = new(g)
        for a in p:
            b = advance(g, b, a)
        x = context(g, b, p, actions) if actions[0] != actions[1] else None
        rows.append(
            dict(
                path=path,
                actions=actions,
                features=x,
                a=i in out["base"],
                b=i in out["alternative"],
                first=i in out["first"],
                strict=i in out["strict"],
                switch=sum(y[1::2]) > sum(y[::2]),
                witness=i in out["verified_gate"],
                probes=y,
            )
        )
    assert len(rows) == 512
    selections = [alarms(g, h, rows) for h in range(6)]
    results = [
        {m: readout(rows, selected) for m, selected in fit.items()}
        for fit in selections
    ]
    return dict(rows=rows, selections=selections, results=results)


def interval(values):
    mu = mean(values)
    r = 1.96 * stdev(values) / len(values) ** 0.5
    return [round(v, 4) for v in (mu, mu - r, mu + r)]


def trajectory(label):
    out = load(lab / f"{label}-outcomes.gz")
    base = set(out["base"])
    result = {}
    for m in ["distilled", "flat", "refute", "incremental", "conjunction", "commit"]:
        effects = []
        for h in range(6):
            current = base
            ever = base
            for t in out[m + str(h)]:
                assert set(t["held"]) | set(t["lost"]) == current
                new = set(t["held"]) | set(t["acquired"]) | set(t["recovered"])
                assert len(new) == t["total"] and new - ever == set(t["acquired"])
                assert (new - current) & ever == set(t["recovered"])
                assert new - base == set(t["gained_from_base"]) and base - new == set(
                    t["lost_from_base"]
                )
                current = new
                ever = ever | new
            effects.append([int(i in current) - int(i in base) for i in range(512)])
        result[m] = dict(
            gain=[d.count(1) for d in effects],
            loss=[d.count(-1) for d in effects],
            net=[sum(d) for d in effects],
            ci=interval([100 * mean(z) for z in zip(*effects)]),
        )
    return dict(
        base=len(base),
        b=len(out["alternative"]),
        strict=len(out["strict"]),
        witness=len(out["verified_gate"]),
        methods=result,
    )


def diagnose():
    check_seal()
    for label in ["c0", "o0", "c1", "o1"]:
        info = panel(label)
        info["policies"] = trajectory(label)
        write(lab / f"{label}-diagnosis.gz", info)
        a = [h["alarm"] for h in info["results"]]
        print(
            label,
            {
                k: round(mean(h[k] for h in a), 3)
                for k in a[0]
                if all(h[k] is not None for h in a)
            },
            info["policies"]["methods"]["refute"],
            flush=True,
        )


if __name__ == "__main__":
    diagnose()
