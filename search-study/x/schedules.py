"""Paired within-history estimates and a conditional exact randomisation diagnostic."""

from statistics import mean
from collections import Counter
from followup import exam, folder, dst, policies, finish, out, read, put
from inputs import board, options
from measure import interval
from score import move


def audit(h, truth):
    proof = read(exam / f"proof-{h}.gz")
    g = read(exam / f"games-{h}.gz")
    assert finish(g["names"], read(exam / f"duel-{h}.gz"), g["rows"]) == g["scores"]
    for (a, z), t in zip(proof["rows"], truth, strict=True):
        assert dict(zip(a[::2], a[1::2])) == t and len(z) == 2 * len(proof["names"])
        assert all(-1 <= v <= t[m] for m, v in zip(z[::2], z[1::2]))
    wins = {
        m: {i for i, (_, z) in enumerate(proof["rows"]) if z[2 * k + 1] == 1}
        for k, m in enumerate(proof["names"])
    }
    original = wins["entry"]
    t = read(folder / f"path-{h}.gz")
    times = ["time" + str(k) for k in range(len(t["cases"]))]
    actual = times[t["cases"].index(t["actual"])]
    assert wins["defer"] == wins[actual] and g["scores"]["defer"] == g["scores"][actual]
    data = {
        m: dict(
            direct=25 * mean(v),
            guarantees=len(wins[m]),
            loss=len(original - wins[m]),
            gain=len(wins[m] - original),
        )
        for m, v in g["scores"].items()
    }
    data["random"] = {k: mean(data[m][k] for m in times) for k in data["entry"]}
    hist = {}
    donors = read(out / f"study-{h}.gz")["rounds"]
    for p in policies:
        last = ever = safe = original
        trace = []
        for j, r in enumerate(read(dst / f"splice-{h}.gz")):
            action = r["actions"][p]
            m = action["take"]
            cur = wins[p + str(j + 1)]
            assert m or cur == last
            safe = safe & cur
            used = False
            if m:
                used = any(
                    any(x["decisions"][k]["take"] == j for x in donors)
                    for k in r["offers"][m]["origin"]
                )
            trace.append(
                dict(
                    origin=m,
                    was_deployed=used,
                    novel=sorted(cur - ever),
                    lost=sorted(last - cur),
                    back=sorted((cur & ever) - last),
                    safe=len(safe),
                    total=len(cur),
                )
            )
            last, ever = cur, ever | cur
        hist[p] = trace
    return dict(
        start=len(original),
        data=data,
        paths=hist,
        possible=[sum(g["scores"][m]) for m in times],
        observed=sum(g["scores"]["defer"]),
        optimism=max(data[m]["direct"] for m in times),
        clean_best=max(
            [50] + [data[m]["direct"] for m in times if not data[m]["loss"]]
        ),
    )


def summarize(rows):
    def diff(a, b):
        return {
            k: interval([r["data"][a][k] - r["data"][b][k] for r in rows])
            for k in rows[0]["data"][a]
        }

    table = {}
    for name in ["entry", "restricted10", "pooled10", "defer", "random"]:
        table[name] = {
            k: interval([r["data"][name][k] for r in rows])
            for k in rows[0]["data"][name]
        }
    changes = {}
    for p in policies:
        trace = [v for r in rows for v in r["paths"][p] if v["origin"]]
        changes[p] = dict(
            accepted=len(trace),
            safe=sum(r["paths"][p][-1]["safe"] for r in rows),
            unused=sum(not t["was_deployed"] for t in trace),
            origins=dict(Counter(t["origin"] for t in trace)),
            net_sign=[
                sum(
                    (len(v["novel"]) + len(v["back"]) - len(v["lost"])) * s > 0
                    for v in trace
                )
                for s in (1, -1)
            ],
            **{k: sum(len(t[k]) for t in trace) for k in ("novel", "back", "lost")},
        )
    counts = Counter({0: 1})
    for r in rows:
        nxt = Counter()
        for v in r["possible"]:
            for x, n in counts.items():
                nxt[x + v] += n
        counts = nxt
    observed = sum(r["observed"] for r in rows)
    return dict(
        original=sum(r["start"] for r in rows),
        table=table,
        changes=changes,
        timing=diff("defer", "random"),
        pool=diff("pooled10", "restricted10"),
        observed=observed,
        tail=sum(n for x, n in counts.items() if x >= observed),
        total=sum(counts.values()),
        optimistic=interval([r["optimism"] for r in rows]),
        clean_best=interval([r["clean_best"] for r in rows]),
    )


if __name__ == "__main__":
    truth = []
    for root in read(exam / "end.json.gz"):
        b, c = board(root)
        truth.append({m: move(b, c, m) for m in options(b, c)})
    rows = [audit(h, truth) for h in range(12)]
    summary = summarize(rows)
    put(exam / "trajectories.gz", rows)
    put(exam / "summary.json", summary)
    print(summary["table"]["defer"], summary["timing"])
    print(summary["changes"], summary["pool"])
