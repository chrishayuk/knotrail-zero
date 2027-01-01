"""Reconstruct legal games and paired history summaries. No training."""

from statistics import mean
from forks import dest, read, put, sha, source
from replay import board
from panel import options, apply
from score import move
from measure import interval


def scores(h):
    starts = [board(r) for r in read(dest / f"o-{h}.gz")]
    games = read(dest / f"games-{h}.gz")
    assert len(starts) == 16 and len(games["rows"]) == 32
    margins = {m: [] for m in games["names"]}
    for j, row in enumerate(games["rows"]):
        start, c = starts[j // 2]
        assert c == "B"
        for name, path in zip(games["names"], row, strict=True):
            b = list(start)
            for t, m in enumerate(bytes.fromhex(path)):
                apply(b, "BW"[t % 2], m)
            assert all(not options(b, s) for s in "BW")
            margins[name].append((b.count("B") - b.count("W")) * (-1) ** (j % 2))
    return margins


def audit(h, truth, names, limits):
    q = read(dest / f"choices-{h}.gz")
    assert len(q["rows"]) == len(limits) == 256
    assert all(
        len(x) == len(q["names"]) and min(x) >= 0 and max(x) < n
        for x, n in zip(q["rows"], limits, strict=True)
    )
    moves = {m: [x[i] for x in q["rows"]] for i, m in enumerate(q["names"])}

    def differences(a, b):
        return [
            j for j, (x, y) in enumerate(zip(moves[a], moves[b], strict=True)) if x != y
        ]

    proof = read(dest / f"proof-{h}.gz")
    assert proof["names"] == q["names"]
    for (raw, z), t in zip(proof["rows"], truth, strict=True):
        assert dict(zip(raw[::2], raw[1::2])) == t and len(z) == 2 * len(q["names"])
        assert all(-1 <= v <= t[m] for m, v in zip(z[::2], z[1::2]))
    wins = {
        m: {j for j, (_, z) in enumerate(proof["rows"]) if z[2 * i + 1] == 1}
        for i, m in enumerate(proof["names"])
    }
    margins = scores(h)
    points = {
        k: 100 * mean((1 + (v > 0) - (v < 0)) / 2 for v in vs)
        for k, vs in margins.items()
    }

    def change(a, b):
        return dict(
            changed=differences(a, b),
            gained=sorted(wins[b] - wins[a]),
            lost=sorted(wins[a] - wins[b]),
        )

    fork = read(dest / f"fork-{h}.gz")
    assert fork["final"] == fork["replay"] == source(h)["hist"][-1]["pin"]
    cell = []
    for r in names:
        g = r["parent"]
        assert source(h)["hist"][0]["terms"][g][-1] == 0
        cut = f"cut{g}"
        row = dict(
            parent=g,
            children=len(r["children"]),
            positive=r["delta"] > 0,
            predicted=r["estimate"] > 0,
        )
        for mode in ("release", "mute", "cut"):
            row[mode] = change("on", mode + str(g))
        row["score_delta"] = points["on"] - points[cut]
        row["guarantee_delta"] = len(wins["on"]) - len(wins[cut])
        row["blocks"] = []
        for z, (_, refit) in enumerate(fork["branches"][str(g)], 2):
            original = source(h)["hist"][z]

            def block(x):
                return {
                    tuple(t[1:4]) for t in x["terms"] if (t[0] - 1200) // 20 == z - 1
                }

            row["blocks"].append(
                [
                    len(block(original) - block(refit)),
                    len(block(refit) - block(original)),
                    original["digest"] != refit["digest"],
                ]
            )
        cell.append(row)
    assert names[0]["anchor"]
    cut = f"cut{names[0]['parent']}"
    points["anchor"] = points[cut]
    for label, strategy in (("forecast", "predicted"), ("private", "positive")):
        points[label] = points["on" if cell[0][strategy] else cut]
    trajectory = {}
    for learner in ("on", "fixed", "own"):
        entry = "on" if learner == "on" else cut
        seq = [entry] + [learner + str(j) for j in range(1, 5)]
        ever = set()
        traj = []
        for j, m in enumerate(seq):
            diff = set(differences("on" + str(j) if j else "on", m))
            old = wins[seq[max(0, j - 1)]]
            traj.append(
                dict(
                    wins=len(wins[m]),
                    different=sorted(diff),
                    lost=sorted(old - wins[m]),
                    new=sorted(wins[m] - ever),
                    recovered=sorted((wins[m] - old) & ever),
                    retained=len(wins[m] & wins[entry]),
                    changed=change(entry, m),
                )
            )
            ever |= wins[m]
        trajectory[learner] = traj
    experience = []
    for j, d in enumerate(read(dest / f"develop-{h}.gz"), 1):
        assert d["fits"]["on"]["observations"] == d["fits"]["fixed"]["observations"]
        pairs = [(u, v) for _, a, b in d["traces"] for u, v in zip(a, b, strict=True)]
        assert len(pairs) == 120 and all(
            u[1:] == v[1:] for u, v in pairs if u[1:3] == v[1:3]
        )
        experience.append(
            dict(
                boards=sum(u[1:3] != v[1:3] for u, v in pairs),
                actions=sum(u[0] != v[0] for u, v in pairs),
                response=len(differences("fixed" + str(j), "own" + str(j))),
                accept={m: x["after"]["selected"] != 99 for m, x in d["fits"].items()},
            )
        )
    return dict(
        margins=margins,
        points=points,
        trajectory=trajectory,
        experience=experience,
        parents=cell,
    )


def summary(data):
    def ci(fn):
        return interval([fn(d) for d in data])

    def d_rate(d, m, j):
        return len(d["trajectory"][m][j]["different"]) * 100 / 256

    results = {}
    for m in ("on", "fixed", "own"):
        results[m] = dict(
            disagreement=[ci(lambda d: d_rate(d, m, j)) for j in range(5)],
            delta=ci(lambda d: d_rate(d, m, 4) - d_rate(d, m, 0)),
        )
        for key in ["wins", "retained", "new", "lost", "recovered"]:
            results[m][key] = [
                ci(
                    lambda d: d["trajectory"][m][j][key]
                    if key in ("wins", "retained")
                    else len(d["trajectory"][m][j][key])
                )[0]
                for j in range(5)
            ]
        results[m]["accepted"] = sum(
            x["accept"][m] for d in data for x in d["experience"]
        )
    results["feedback"] = ci(lambda d: 100 * d["experience"][-1]["response"] / 256)
    results["different_boards"] = [
        sum(d["experience"][j]["boards"] for d in data) for j in range(4)
    ]
    results["feedback_increment"] = ci(
        lambda d: d_rate(d, "own", 4) - d_rate(d, "fixed", 4)
    )
    results["score"] = {
        m: ci(lambda d: d["points"][m])
        for m in "on anchor temporary flat private forecast on4 fixed4 own4".split()
    }
    results["paired"] = {
        a + "-" + b: ci(lambda d: d["points"][a] - d["points"][b])
        for a, b in [
            ("on", "anchor"),
            ("private", "on"),
            ("forecast", "on"),
            ("private", "temporary"),
            ("private", "flat"),
            ("forecast", "temporary"),
            ("forecast", "flat"),
            ("on4", "fixed4"),
            ("on4", "own4"),
            ("fixed4", "own4"),
            ("on4", "on"),
        ]
    }
    allrows = [r for d in data for r in d["parents"]]
    for mode in ("release", "mute", "cut"):
        results[mode] = {
            f: sum(len(r[mode][f]) for r in allrows)
            for f in ["changed", "lost", "gained"]
        }
        results[mode]["active"] = sum(bool(r[mode]["changed"]) for r in allrows)
        results[mode]["count"] = sum(
            bool(r[mode]["lost"] or r[mode]["gained"]) for r in allrows
        )
    results["learning"] = {
        k: sum(r[k] for r in allrows) for k in ("positive", "predicted", "children")
    }
    results["learning"].update(
        correct=sum(r["positive"] == r["predicted"] for r in allrows),
        n=len(allrows),
        ahead=sum(r["score_delta"] > 0 for r in allrows),
        private_and_ahead=sum(r["positive"] and r["score_delta"] > 0 for r in allrows),
    )
    for k, v in results.items():
        print(k, v)
    put(dest / "summary.json", results)


if __name__ == "__main__":
    for f, v in read(dest / "lock.json").items():
        assert sha((dest / f).read_bytes()) == v
    truth = []
    for root in read(dest / "end.json.gz"):
        b, c = board(root)
        truth.append({m: move(b, c, m) for m in options(b, c)})
    assert len(truth) == 256
    limits = [len(options(*board(row))) for row in read(dest / "actions.gz")]
    selection = read(dest / "selection.json")
    data = [
        audit(h, truth, [r for r in selection if r["history"] == h], limits)
        for h in range(12)
    ]
    put(dest / "trajectories.gz", data)
    summary(data)
