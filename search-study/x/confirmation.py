"""Fresh qualification of delayed acceptance versus matched random timing."""

from statistics import mean
from replicate import (
    exclude,
    rep,
    reserve,
    models,
    read,
    put,
    sha,
    identity,
    source,
    lab,
    cpu,
)
from branches import decide, arena, finish
from inputs import options, board, samples
from examine import prove
from measure import interval
from score import move


def recover(h):
    run = read(rep / f"run-{h}.gz")
    start = source(h)["hist"][-1]["terms"]
    current = start
    pending = None
    stages = {}
    for j, (r, lesson) in enumerate(
        zip(run["rounds"], read(rep / f"input-{h}.gz"), strict=True)
    ):
        receipt = r["proposals"][identity(current)]
        g = r["games"]
        assert finish(g["names"], lesson["private"], g["rows"]) == g["scores"]
        act = decide(j, "defer", receipt, g["scores"], pending)
        assert act == r["decisions"]["defer"]
        if act["take"] is not None:
            current = pending["terms"]
        assert identity(current) == r["after"]
        pending = (
            dict(first=act["first"], terms=receipt["trial"]["terms"])
            if act["offer"] == "suspended"
            else None
        )
        stages[f"step{j}"] = current
    assert current == run["final"]
    return {
        "entry": start,
        "defer": current,
        **models(h, run["paths"], current),
    }, stages


def audit(h, truth):
    t = read(rep / f"run-{h}.gz")["paths"]
    p = read(rep / f"proof-{h}.gz")
    g = read(rep / f"games-{h}.gz")
    assert finish(g["names"], read(rep / f"duel-{h}.gz"), g["rows"]) == g["scores"]
    for (a, z), v in zip(p["rows"], truth, strict=True):
        assert dict(zip(a[::2], a[1::2])) == v and len(z) == 2 * len(p["names"])
        assert all(-1 <= u <= v[m] for m, u in zip(z[::2], z[1::2]))
    wins = {
        m: {i for i, (_, z) in enumerate(p["rows"]) if z[2 * j + 1] == 1}
        for j, m in enumerate(p["names"])
    }
    actual = "time" + str(t["cases"].index(t["actual"]))
    assert wins["defer"] == wins[actual] and g["scores"]["defer"] == g["scores"][actual]
    entry = wins["entry"]
    data = {
        m: dict(
            loss=len(entry - wins[m]),
            gain=len(wins[m] - entry),
            direct=25 * mean(v),
            guarantees=len(wins[m]),
        )
        for m, v in g["scores"].items()
    }
    data["random"] = {
        k: mean(data[f"time{i}"][k] for i in range(len(t["cases"])))
        for k in data["entry"]
    }
    last = ever = safe = entry
    path = []
    for j in range(10):
        cur = wins[f"step{j}"]
        safe = safe & cur
        path.append(
            dict(
                new=sorted(cur - ever),
                back=sorted((cur & ever) - last),
                lost=sorted(last - cur),
                safe=len(safe),
                total=len(cur),
            )
        )
        last, ever = cur, ever | cur
    return dict(data=data, adopt=t["actual"], cases=len(t["cases"]), path=path)


def analyze():
    truth = []
    for root in read(rep / "end.json.gz"):
        b, c = board(root)
        truth.append({m: move(b, c, m) for m in options(b, c)})
    rows = [audit(h, truth) for h in range(12)]
    summary = {
        m: {k: interval([r["data"][m][k] for r in rows]) for k in rows[0]["data"][m]}
        for m in ("defer", "entry", "random")
    }
    summary["defer_minus_random"] = {
        k: interval([r["data"]["defer"][k] - r["data"]["random"][k] for r in rows])
        for k in summary["defer"]
    }
    summary["count"] = sum(len(r["adopt"]) for r in rows)
    summary["schedules"] = sum(r["cases"] for r in rows)
    put(rep / "summary.json", summary)
    put(rep / "trajectories.gz", rows)
    print(summary)


if __name__ == "__main__":
    lock = read(rep / "lock.json")
    assert len(lock) == 24 and all(
        sha((rep / n).read_bytes()) == v for n, v in lock.items()
    )
    seen = exclude()
    for h in range(12):
        reserve(rep / f"input-{h}.gz", seen)
    put(rep / "end.json.gz", samples(True, 512, 125000000, seen))
    costs = []
    for h in range(12):
        f = lab / f"cert-{h}.json"
        roots = samples(False, 128, 126000000 + h, seen)
        put(rep / f"duel-{h}.gz", roots)
        if not f.exists():
            t = cpu()
            roster, steps = recover(h)
            put(rep / f"games-{h}.gz", arena(h, roster, roots))
            put(f, dict(direct=cpu() - t, solver=prove(h, {**roster, **steps}, rep)))
        costs.append(read(f))
        print(h, flush=True)
    if not (rep / "exam.json").exists():
        put(rep / "exam.json", costs)
    analyze()
