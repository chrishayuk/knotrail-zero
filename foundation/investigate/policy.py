"""Learn selects criteria. Zero supplies games, sensors and a two-query interface."""

from games import work, g, out, panel
from paired import request, pin
from pathlib import Path
import subprocess
import hashlib
import itertools
import gzip
import tempfile
import os
import sys
import json
import resource
from collections import Counter

bench = "485d95986be42ffbebd481a08d175215c349d1fbb5adfda82807e47589e393be"
criteria = "rdxf"  # random permutation, diversity, disagreement, refutation
orders = ["".join(q) for q in itertools.product(criteria, repeat=2)]
pairs = list(itertools.combinations(range(4), 2))


def cpu():
    return sum(sum(resource.getrusage(i)[:2]) for i in (-1, 0))


def events(games):
    for j, (r, seed, seats) in enumerate(games):
        for s, z in enumerate(seats):
            if len(z) > 2:
                yield j, r, s, z


def public(games, record):
    # Test labels never sent to either worker. BENCH obtains move predictions only.
    rows = []
    for j, r, s, z in events(games):
        for a in z[4]:
            rows.append(
                dict(
                    rows=[list(v) for v in zip(*a["panel"])],
                    costs=[1] * 4,
                    budget=2,
                    observations=[],
                )
            )
    exe = Path(os.environ.get("INVEST_WORKER", "/private/tmp/learn060-worker-v1"))
    assert hashlib.sha256(exe.read_bytes()).hexdigest() == bench
    resp = subprocess.check_output(
        [exe], input="".join(json.dumps(t) + "\n" for t in rows), text=True, timeout=90
    )
    values = []
    for t, line in zip(rows, resp.splitlines(), strict=True):
        reply = json.loads(line)
        assert reply["ok"]
        scores = [0] * 4
        for k, c, v in reply["ranking"]:
            assert c == 1
            scores[k] = v
        assert scores == [
            sum(x != y for x, y in itertools.combinations(column, 2))
            for column in zip(*t["rows"])
        ]
        values.append(scores)
    g.write(out / (record + ".gz"), values)
    return values


def choose(a, key, skip=None):
    live = [i for i in range(4) if i != skip]
    if key == "r":
        return live[0]
    if key == "f":
        return next(i for i in a["order"] if i != skip)
    if key == "x":
        return max(live, key=a["split"].__getitem__)
    assert key == "d"
    return max(
        live,
        key=lambda i: sum(
            (a["patterns"][i] ^ a["patterns"][j]).bit_count()
            for j in (live if skip is None else [skip])
        ),
    )


def indices(e, key, first=(None, None)):
    return tuple(choose(a, key, p) for a, p in zip(e["arms"], first))


def observe(e, first):
    return [a[i] for a, i in zip(e["reveal"], first)]


def decision(e, first, second=None):
    totals = observe(e, first)
    if second is not None:
        assert all(a != b for a, b in zip(first, second))
        totals = [x + y for x, y in zip(totals, observe(e, second))]
    return (totals[1] > totals[0]) - 0.0, totals[0] == totals[1]


def switch(e, order):
    first = indices(e, order[0])
    return decision(e, first, indices(e, order[1], first))[0]


def uniform(e):
    return (
        sum(
            decision(e, (a, c), (b, d))[0]
            for (a, b), (c, d) in itertools.product(pairs, repeat=2)
        )
        / 36
    )


def exposed(games, values):
    it = iter(values)
    for j, r, s, z in events(games):
        arms = [
            dict(patterns=a["patterns"], split=next(it), order=a["order"]) for a in z[4]
        ]
        n, x = z[1], z[3]
        attrs = [
            int(n <= 28),
            int(n <= 34),
            int(x[0] < 35000),
            x[1],
            int(x[2] <= 250000),
            int(x[5] > x[11]),
            int(x[6] > x[12]),
            int(x[7] > x[13]),
        ]
        yield dict(
            group=r,
            event=r + "-" + str(s),
            arms=arms,
            attrs=attrs,
            reveal=[[p[1] for p in a["probe"]] for a in z[4]],
        )
    assert next(it, None) is None


def sequence(e, fixed):
    first = indices(e, fixed[0])
    a, b = observe(e, first)
    return (
        [a, b, int(b > a), int(a == b)]
        + e["attrs"][:5]
        + [arm["split"][i] for arm, i in zip(e["arms"], first)]
    )


def choices(e, role, parent):
    if role == "order":
        return orders, [0]
    if role == "direct":
        return ["switch"], e["attrs"]
    return list(criteria), sequence(e, parent["fixed"])


def make(e, role, parent, scope, labels=None):
    arms, attrs = choices(e, role, parent)
    for arm in arms:
        r = dict(
            group=e["group"],
            event=e["event"],
            arm=arm,
            attrs=attrs,
            base=0,
            permission=role + "-once-A",
            pin=scope,
            offer=e["event"] + "/" + arm,
        )
        if labels is not None:
            r["gain"] = labels[arm]
        yield r


def fit(role, h, parent, inputs, ys):
    scope = g.digest([g.load(out / "native.json"), pin, bench, h, role, parent])
    data = []
    for e, y in zip(inputs, ys, strict=True):
        if role == "order":
            base = uniform(e)
            labels = {k: y * (switch(e, k) - base) for k in orders}
        elif role == "direct":
            labels = {"switch": 2 * y - 1}
        else:
            order = parent["fixed"]
            labels = {
                k: y * (switch(e, order[0] + k) - switch(e, order)) for k in criteria
            }
        data.extend(make(e, role, parent, scope, labels))
    mode = "pooled" if role in ("order", "pool") else "context"
    sig = g.digest([mode, data])
    dbfile = work / (sig + ".core.gz")
    cache = work / (sig + ".json")
    if not cache.exists():
        start = cpu()
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            db = Path(tmp) / "learner"
            fit = request(db, "fit", mode=mode, rows=data)
            read = request(db, "read", pin=fit["pin"])
            assert all(read[k] == fit[k] for k in ["pin", "scores", "selected"])
            raw = db.read_bytes()
            dbfile.write_bytes(gzip.compress(raw, mtime=0))
        g.write(cache, [fit, len(raw), cpu() - start])
    res, size, time = g.load(cache)
    assert len(gzip.decompress(dbfile.read_bytes())) == size
    return dict(
        scope=scope,
        role=role,
        db=sig,
        nbytes=size,
        seconds=time,
        record=res,
        sha=hashlib.sha256(dbfile.read_bytes()).hexdigest(),
    )


def predict(model, parent, inputs):
    rows = [r for e in inputs for r in make(e, model["role"], parent, model["scope"])]
    dbfile = work / (model["db"] + ".core.gz")
    assert hashlib.sha256(dbfile.read_bytes()).hexdigest() == model["sha"]
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        db = Path(tmp) / "learner"
        db.write_bytes(gzip.decompress(dbfile.read_bytes()))
        result = request(db, "predict", pin=model["record"]["pin"], rows=rows)
    outputs = []
    for e, z in zip(inputs, result["events"], strict=True):
        assert not z["group_overlap"] and z["event"] == e["event"]
        k = z["choice"]
        outputs.append(
            [None if k is None else k.split("/")[-1], [v["reason"] for v in z["votes"]]]
        )
    return outputs


def acquire(h):
    games = panel(h)
    v = public(games, "read" + str(h))
    inp = list(exposed(games, v))
    chunks = [
        [e for e, (j, *_) in zip(inp, events(games)) if j // 64 == k] for k in range(3)
    ]

    def labels(part):
        return [
            (z[4][1]["test"][1][1] - z[4][0]["test"][1][1]) / 2
            for j, r, s, z in events(games)
            if j // 64 == part
        ]

    order = fit("order", h, {}, chunks[0], labels(0))
    nomination = predict(order, {}, chunks[1])
    assert len({r[0] for r in nomination}) == 1
    parent = dict(fixed=nomination[0][0] or "rr", pin=order["record"]["pin"])
    context = fit("adapt", h, parent, chunks[1], labels(1))
    pool = fit("pool", h, parent, chunks[1], labels(1))
    grants = predict(context, parent, chunks[2])
    imitation = [
        switch(e, parent["fixed"][0] + (k or parent["fixed"][1]))
        for e, (k, _) in zip(chunks[2], grants)
    ]
    direct = fit(
        "direct", h, dict(parent, gate=context["record"]["pin"]), chunks[2], imitation
    )
    result = dict(
        order=order,
        nomination=nomination[0],
        parent=parent,
        context=context,
        pool=pool,
        direct=direct,
        imitation=Counter(imitation),
        origins=[g.digest(sorted(set(e["group"] for e in seq))) for seq in chunks],
    )
    g.write(out / f"learner{h}.json", result)
    print(
        h,
        parent["fixed"],
        context["record"]["selected"],
        direct["record"]["selected"],
        flush=True,
    )


def seal():
    return dict(
        worker=pin,
        splitter=bench,
        models=[
            g.digest(
                [
                    panel(h),
                    g.load(out / f"learner{h}.json"),
                    g.load(out / f"read{h}.gz"),
                ]
            )
            for h in range(6)
        ],
        source={
            name: hashlib.sha256((out.parent / name).read_bytes()).hexdigest()
            for name in ("query.rs", "games.py", "policy.py", "measure.py")
        },
    )


if __name__ == "__main__":
    for h in range(6):
        acquire(h)
    if "--freeze" in sys.argv:
        g.write(out / "freeze.json", seal())
