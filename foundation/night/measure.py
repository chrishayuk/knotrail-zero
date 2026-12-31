"""Read sealed evaluations, average fits inside independent boards and opening pairs."""

import gzip
import json
from pathlib import Path
from statistics import mean, stdev

lab = Path("work/night")


def read(name):
    p = lab / name
    return json.loads(
        gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    )


def ci(xs):
    mu = mean(xs)
    radius = 1.96 * stdev(xs) / len(xs) ** 0.5
    return [round(v, 4) for v in (mu, mu - radius, mu + radius)]


def contest(label, rival):
    data = read(f"{label}-{rival}.json")
    base = data["base"]["pairs"]
    results = {}
    for m in [
        "base",
        "alternative",
        "flat",
        "distilled",
        "incremental",
        "refute",
        "conjunction",
    ]:
        records = [data[m]] if m in data else [data[m + str(i)] for i in range(6)]
        xs = [mean(row) for row in zip(*(r["pairs"] for r in records), strict=True)]
        assert len(xs) == len(base) == 128
        results[m] = dict(
            scores=[r["score"] for r in records],
            score=ci(xs),
            delta=ci([v - b for v, b in zip(xs, base)]),
        )
    return results


def signals(label):
    d = read(f"{label}-diagnosis.gz")
    a = read(f"{label}-avoidable.gz")
    rows = d["rows"]
    plans = d["selections"]
    ids = plans[0]["all"]
    means = {}
    for mode in plans[0]:
        group = [r[mode] for r in d["results"]]
        means[mode] = {
            k: mean(r[k] for r in group)
            for k in group[0]
            if all(r[k] is not None for r in group)
        }
        means[mode]["pooled_precision"] = (
            means[mode]["tp"] / means[mode]["alarms"] if means[mode]["alarms"] else None
        )
    events = dict(
        failure={i for i, x in enumerate(rows) if not x["a"]},
        safe={i for i, x in enumerate(rows) if x["strict"] and not x["a"]},
        available={i for i, x in enumerate(rows) if x["b"] and not x["a"]},
        **{
            k: set(v["ids"])
            for k, v in a["cases"].items()
            if k
            in (
                "avoidable",
                "unwinnable",
                "later",
                "better",
                "suboptimal",
                "missed_win",
            )
        },
    )
    weights = [mean(i in t["alarm"] for t in plans) for i in ids]
    evidence = {}
    for name, ys in events.items():
        rate = mean(i in ys for i in ids)
        # Covariance with the alarm is the per-root surplus over exact K random.
        # Influence function for the product of the two sample means.
        effects = [
            100 * (w - mean(weights)) * (int(i in ys) - rate)
            for w, i in zip(weights, ids)
        ]
        evidence[name] = dict(
            count=len(ys),
            eligible=len(set(ids) & ys),
            found=[len(ys & set(t["alarm"])) for t in plans],
            random=rate * sum(weights),
            confidence=mean(len(ys & set(t["confidence"])) for t in plans),
            surplus_pp=ci(effects),
        )
    # Secondary, post hoc. Query A on each tape first. Only if it fails,
    # query B on that tape, stopping on the first witnessed winning replacement.
    lines = 0
    switches = 0
    for row in rows:
        changed = False
        for u, v in zip(row["probes"][::2], row["probes"][1::2]):
            lines += 1
            if u <= 0:
                lines += 1
                if v == 1:
                    changed = True
                    switches += 1
                    break
        assert not (changed and row["a"])
        assert row["witness"] == (row["b"] if changed else row["a"])
    return dict(
        means=means,
        events=evidence,
        policies=d["policies"],
        lines=lines,
        switches=switches,
        ablation={
            kind: [len(r["changed"]) for r in a["effects"] if r["kind"] == kind]
            for kind in ("mute", "remove")
        },
    )


def report():
    table = {}
    for label in ("c0", "c1", "o0", "o1"):
        table[label] = signals(label)
        for rival in ("direct", "arena" if label[0] == "c" else "uct300"):
            table[label][rival] = contest(label, rival)
    return table


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True, allow_nan=False))
