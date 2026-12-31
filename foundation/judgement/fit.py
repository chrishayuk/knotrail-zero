"""Fit the pinned Learn value comparator and small experimental contrastive heads."""

from judge_data import lab, out, g, np, training, source, arms, sigmoid
from paired import request, row, pin
from statistics import mean
import tempfile
from pathlib import Path
import resource
import time


def cpu():
    t = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time() + t.ru_utime + t.ru_stime


def learn(h, arm, records):
    info = dict(
        arm="grant",
        permission="first-then-seven-stop",
        pin=g.digest(
            [pin, arm, h, source(h)[0][0]["scope"], sorted(set(r[5] for r in records))]
        ),
        base=0,
    )
    data = []
    for r, i, seat, x, y, _ in records:
        event = f"{r}-{i}-{seat}"
        cell = sum(v << j for j, v in enumerate(x[:4]))
        data.append(
            dict(
                row(info, dict(group=r, event=event, offer=event + "-yes"), cell),
                gain=y,
            )
        )
    with tempfile.TemporaryDirectory(dir=lab) as d:
        db = Path(d) / "core"
        model = request(db, "fit", mode="context", rows=data)
        read = request(db, "read", pin=model["pin"])
        assert all(read[k] == model[k] for k in ("selected", "scores", "pin"))
        probe = [
            row(info, dict(group="fresh", event=f"q-{i}", offer=f"o-{i}"), i)
            for i in range(16)
        ]
        votes = request(db, "predict", pin=model["pin"], rows=probe)["events"]
        assert all(not v["group_overlap"] for v in votes)
        values = []
        for v in votes:
            estimates = [z["offers"][0]["estimate"] for z in v["votes"]]
            values.append(mean([z[0] for z in estimates if z] or [0.0]))
        if arm == "cross":
            first = source(h)[2]
            assert first["model"]["selected"] == model["selected"]
            assert first["decision"] == [int(z["choice"] is not None) for z in votes]
        return dict(
            fit=model,
            values=values,
            probes=votes,
            bytes=db.stat().st_size,
            stamp=g.digest(data),
        )


def compare_pairs(records, h):
    # Same source, different opening. Pair sampling depends on identities only.
    rng = np.random.default_rng(80400 + h)
    pairs = []
    for i in range(12):
        ids = [j for j, r in enumerate(records) if r[1] == i]
        for a in ids:
            other = [b for b in ids if records[a][0] != records[b][0]]
            if other:
                pairs.extend(
                    (a, int(b)) for b in rng.choice(other, size=2, replace=True)
                )
    return np.array(pairs, dtype=int).T


def fit_head(name, x, y, pairs):
    if name == "coarse":
        x = x[:, :4]
    x = np.column_stack([x, np.ones(len(x))])
    if name in ("rank", "coarse"):
        a, b = pairs
        x = x[a] - x[b]
        target = (np.sign(y[a] - y[b]) + 1)[:, None] / 2
    elif name == "split":
        target = np.column_stack([np.maximum(y, 0), np.maximum(-y, 0)])
    else:
        target = (y + 1)[:, None] / 2
    w = np.zeros((x.shape[1], target.shape[1]))
    for _ in range(64):
        gradient = x.T @ (sigmoid(x @ w) - target) / len(x)
        w -= 0.5 * (gradient + 0.05 * w)
    return w.tolist()


def fit(h, arm):
    records = training(h, arm)
    x = np.array([r[3] for r in records])
    y = np.array([r[4] for r in records])
    a, b = compare_pairs(records, h)
    times = {}
    start = cpu()
    c = learn(h, arm, records)
    times["learn"] = cpu() - start
    heads = {}
    for name in ("point", "split", "rank", "coarse"):
        start = cpu()
        heads[name] = fit_head(name, x, y, (a, b))
        times[name] = cpu() - start
    return dict(
        learn=c,
        heads=heads,
        rows=len(records),
        groups=len({z[0] for z in records}),
        pairs=len(a),
        data=g.digest(records),
        producers=sorted({r[5] for r in records}),
        deployed=source(h)[0][0]["scope"],
    ), times


def seal():
    return [g.digest(g.load(out / f"fit{h}.gz")) for h in range(6)]


if __name__ == "__main__":
    for h in range(6):
        models = {}
        costs = {}
        for arm in arms:
            models[arm], costs[arm] = fit(h, arm)
        g.write(out / f"fit{h}.gz", models)
        if not (out / f"cpu{h}.json").exists():
            g.write(out / f"cpu{h}.json", costs)
        print(h, models["cross"]["rows"], models["larger"]["rows"], flush=True)
    g.write(out / "seal.json", seal())
