"""Recompute paired differences and capability identities without updating any learner."""

from statistics import mean
from curriculum import methods, out, viii, read, put, options, apply
from replay import board
from score import move
from measure import interval


def games(h, folder=out, n=16):
    starts = [board(r) for r in read(folder / f"o-{h}.gz")]
    data = read(folder / f"games-{h}.gz")
    assert len(starts) == n and len(data["rows"]) == 2 * n
    margins = {name: [] for name in data["names"]}
    for j, row in enumerate(data["rows"]):
        start, c = starts[j // 2]
        assert c == "B"
        for name, path in zip(data["names"], row, strict=True):
            b = list(start)
            for t, m in enumerate(bytes.fromhex(path)):
                apply(b, "BW"[t % 2], m)
            assert all(not options(b, s) for s in "BW")
            margins[name].append((b.count("B") - b.count("W")) * (-1) ** (j % 2))
    return {
        m: 50 * mean(1 + (v > 0) - (v < 0) for v in vs) for m, vs in margins.items()
    }


def diff(x, y):
    return 100 * mean(a != b for a, b in zip(x, y, strict=True))


def history(h, truth, limits):
    scores = games(h)
    q = read(out / f"choices-{h}.gz")
    p = read(out / f"proof-{h}.gz")
    assert p["names"] == q["names"] and len(p["names"]) == 91
    assert all(
        len(v) == 91 and min(v) >= 0 and max(v) < n
        for v, n in zip(q["rows"], limits, strict=True)
    )
    for (raw, z), t in zip(p["rows"], truth, strict=True):
        assert dict(zip(raw[::2], raw[1::2])) == t and len(z) == 182
        assert all(-1 <= v <= t[a] for a, v in zip(z[::2], z[1::2]))
    wins = {}
    points = {}
    for i, m in enumerate(p["names"]):
        wins[m] = {k for k, (_, z) in enumerate(p["rows"]) if z[2 * i + 1] == 1}
        points[m] = dict(
            wins=len(wins[m]),
            accuracy=100
            * mean(
                t[z[2 * i]] == max(t.values()) for t, (_, z) in zip(truth, p["rows"])
            ),
            changed=diff([v[i] for v in q["rows"]], [v[0] for v in q["rows"]]),
        )
        if m in scores:
            points[m]["uct"] = scores[m]
    start = wins["entry"]
    paths = {}
    for m in methods:
        last = ever = safe = start
        trail = []
        for j, r in enumerate(read(out / f"{m}-{h}.gz"), 1):
            name = m + str(j)
            cur = wins[name]
            f = r["fit"]
            new = cur - ever
            back = (cur & ever) - last
            lost = last - cur
            accept = f["after"]["selected"] != 99
            assert len(last) + len(new) + len(back) - len(lost) == len(cur)
            assert accept or cur == last
            safe = safe & cur
            trail.append(
                dict(
                    **points[name],
                    accepted=int(accept),
                    positive=int(bool(new) and not lost),
                    retained=len(start & cur),
                    continuous=len(safe),
                    new=sorted(new),
                    recovered=sorted(back),
                    lost=sorted(lost),
                    private=(f["initial_loss"] - f["after"]["loss"]) / 1e12,
                )
            )
            last, ever = cur, ever | cur
        paths[m] = trail
    old = read(viii / f"exchange/moves-{h}.gz")
    past = []
    for a, b in [("on", "reverse"), ("fixed", "own")]:
        series = [diff(old[a + str(t)], old[b + str(t)]) for t in range(11)]
        assert series[0] == 0
        past.append(series)
    return dict(
        entry=points["entry"], original=sorted(start), trajectory=paths, previous=past
    )


def summary(rows):
    def metrics(r, m):
        return r["entry"] if m == "entry" else r["trajectory"][m][-1]

    table = {}
    for m in ["entry", *methods]:
        q = {
            k: interval([metrics(r, m)[k] for r in rows])
            for k in ("wins", "accuracy", "uct", "changed")
        }
        if m != "entry":
            series = [r["trajectory"][m] for r in rows]
            q.update(
                {
                    k: sum(
                        v[k] if type(v[k]) == int else len(v[k])
                        for s in series
                        for v in s
                    )
                    for k in ("new", "lost", "recovered", "accepted", "positive")
                }
            )
            q["private"] = sum(v["private"] for s in series for v in s)
            q["total"] = sum(s[-1]["wins"] for s in series)
            q["retained"] = sum(s[-1]["retained"] for s in series)
            q["continuous"] = sum(s[-1]["continuous"] for s in series)
            q["distinct"] = sum(
                len(set().union(*(set(v["lost"]) for v in s))) for s in series
            )
            q["remaining_new"] = q["total"] - q["retained"]
            q["curve"] = [sum(s[i]["wins"] for s in series) for i in range(10)]
        table[m] = q
    contrasts = {}
    for m in methods:
        contrasts[m] = {}
        for n in ["entry", *methods]:
            delta = [metrics(r, m)["wins"] - metrics(r, n)["wins"] for r in rows]
            contrasts[m][n] = dict(
                signs=[
                    sum(x > 0 for x in delta),
                    delta.count(0),
                    sum(x < 0 for x in delta),
                ],
                pairs=delta,
                **{
                    k: interval([metrics(r, m)[k] - metrics(r, n)[k] for r in rows])
                    for k in ("wins", "accuracy", "uct")
                },
            )
    return dict(
        initial=sum(len(r["original"]) for r in rows),
        table=table,
        contrasts=contrasts,
        exchange=[
            [interval([r["previous"][i][j] for r in rows]) for j in range(11)]
            for i in range(2)
        ],
    )


if __name__ == "__main__":
    truth = []
    for root in read(out / "end.json.gz"):
        b, c = board(root)
        truth.append({m: move(b, c, m) for m in options(b, c)})
    limits = [len(options(*board(root))) for root in read(out / "ordinary.gz")]
    assert len(truth) == 512 and len(limits) == 256
    rows = [history(h, truth, limits) for h in range(12)]
    put(out / "trajectories.gz", rows)
    s = summary(rows)
    put(out / "summary.json", s)
    print("roots with theoretical wins", sum(max(t.values()) == 1 for t in truth))
    for m, t in s["table"].items():
        print(m, t["wins"][0], t["accuracy"][0], t["uct"][0])
    print(s["contrasts"]["learned"]["uniform"])
