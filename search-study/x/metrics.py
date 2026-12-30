"""History is the paired unit. Gains and losses follow individual roots."""

from statistics import mean
from collections import Counter
from reconstruct import restore, rank, fork_names
from branches import finish
from inputs import out, arms, stages, read, put, board, options
from score import move
from measure import interval
from report import games


def count(x):
    return int(x > 0) - int(x < 0)


def audit(h, truth):
    objects = restore(h)
    proof = read(out / f"proof-{h}.gz")
    names = proof["names"]
    assert names == list(objects)
    for (a, z), t in zip(proof["rows"], truth, strict=True):
        assert dict(zip(a[::2], a[1::2])) == t and len(z) == 2 * len(names)
        assert all(-1 <= v <= t[m] for m, v in zip(z[::2], z[1::2]))
    wins = {
        m: {j for j, (_, z) in enumerate(proof["rows"]) if z[2 * i + 1] == 1}
        for i, m in enumerate(names)
    }
    old = wins["entry"]
    d = read(out / f"duels-{h}.gz")
    p = read(out / f"rank-{h}.gz")
    for gameset, roots in [(d, read(out / f"direct-{h}.gz")), (p["games"], p["rows"])]:
        assert finish(gameset["names"], roots, gameset["rows"]) == gameset["scores"]
    uct = games(h, out, 32)
    result = {}
    for m in stages + fork_names:
        name = m + "10" if m in arms else m
        i = names.index(name)
        result[m] = dict(
            direct=25 * mean(d["scores"][m]),
            uct=uct[m],
            wins=len(wins[name]),
            retained=len(wins[name] & old),
            gained=len(wins[name] - old),
            lost=len(old - wins[name]),
            accuracy=100
            * mean(
                t[z[2 * i]] == max(t.values())
                for t, (_, z) in zip(truth, proof["rows"])
            ),
        )
    assert result["entry"]["direct"] == 50
    assert p["ranks"] == rank(h, p["games"])
    for k in ("first", "second", "veto"):
        result[k] = result[p["ranks"][k]]
    study = read(out / f"study-{h}.gz")
    paths = {}
    for m in arms:
        last = ever = safe = old
        trace = []
        for j, r in enumerate(study["rounds"]):
            act = r["decisions"][m]
            cur = wins[m + str(j + 1)]
            offered = wins[m + "+" + str(j)]
            assert cur == (
                last if act["take"] is None else wins[m + "+" + str(act["take"])]
            )
            new = cur - ever
            lost = last - cur
            recovered = (cur & ever) - last
            assert len(last) + len(new) + len(recovered) - len(lost) == len(cur)
            safe = safe & cur
            trace.append(
                dict(
                    total=len(cur),
                    safe=len(safe),
                    new=sorted(new),
                    lost=sorted(lost),
                    recovered=sorted(recovered),
                    taken=act["take"],
                    offer=len(offered) - len(last),
                    delta=len(cur) - len(last),
                    damage=len(last - offered),
                    benefit=len(offered - last),
                )
            )
            last, ever = cur, ever | cur
        paths[m] = trace
    final = [wins[m + "10"] for m in arms]
    z = study["forks"]["reuse"]["trial"]["terms"][-8:]
    return dict(
        results=result,
        original=sorted(old),
        paths=paths,
        common_loss=sorted(old - set.union(*final)),
        any_new=sorted(set.union(*final) - old),
        conditional=sum(t[3] >= 0 for t in z),
        hindsight=max(result[m]["direct"] for m in arms),
        repeat=p["ranks"]["split"][0] == p["ranks"]["split"][1],
    )


def contrasts(rows, a, b):
    return {
        k: interval([r["results"][a][k] - r["results"][b][k] for r in rows])
        for k in rows[0]["results"][a]
    }


def summarize(rows):
    total = sum(len(r["original"]) for r in rows)
    table = {}
    trajectory = {}
    for m in rows[0]["results"]:
        records = [r["results"][m] for r in rows]
        values = [v["direct"] for v in records]
        table[m] = dict(
            direct=interval(values),
            uct=interval([v["uct"] for v in records]),
            accuracy=mean(v["accuracy"] for v in records),
            wins=sum(v["wins"] for v in records),
            lost=sum(v["lost"] for v in records),
            added=sum(v["gained"] for v in records),
            signs=[sum(count(v - 50) == s for v in values) for s in (1, 0, -1)],
        )
        if m in arms:
            paths = [r["paths"][m] for r in rows]
            changes = [x for p in paths for x in p if x["taken"] is not None]
            omitted = [
                x
                for p in paths
                for j, x in enumerate(p)
                if j not in {y["taken"] for y in p}
            ]
            trajectory[m] = dict(
                accept=len(changes),
                signs=[
                    sum(count(x["delta"]) == s for x in changes) for s in (1, 0, -1)
                ],
                new=sum(len(x["new"]) for x in changes),
                back=sum(len(x["recovered"]) for x in changes),
                loss=sum(len(x["lost"]) for x in changes),
                safe=sum(p[-1]["safe"] for p in paths),
                curve=[sum(p[j]["total"] for p in paths) for j in range(10)],
                idle=sum(all(x["taken"] is None for x in p) for p in paths),
                missed=sum(x["offer"] > 0 for x in omitted),
                clean=sum(bool(x["new"]) and not x["lost"] for x in changes),
            )
    diffs = {
        a + "-" + b: contrasts(rows, a, b)
        for a, b in [
            ("defer", "predict"),
            ("defer", "behaviour"),
            ("first", "second"),
            ("promoted", "second"),
            ("withdrawn", "second"),
            ("both", "withdrawn"),
            ("both", "second"),
        ]
        + [(m, "entry") for m in table]
    }
    return dict(
        original=total,
        table=table,
        changes=trajectory,
        paired=diffs,
        hindsight=interval([r["hindsight"] for r in rows]),
        rankrepeat=sum(r["repeat"] for r in rows),
        lost_everywhere=sum(len(r["common_loss"]) for r in rows),
        new_anywhere=sum(len(r["any_new"]) for r in rows),
        children=[r["conditional"] for r in rows],
    )


if __name__ == "__main__":
    truth = []
    for root in read(out / "end.json.gz"):
        b, c = board(root)
        truth.append({i: move(b, c, i) for i in options(b, c)})
    rows = [audit(h, truth) for h in range(12)]
    put(out / "trajectories.gz", rows)
    s = summarize(rows)
    put(out / "summary.json", s)
    for m, t in s["table"].items():
        print(m, t["direct"], t["lost"], t["added"])
