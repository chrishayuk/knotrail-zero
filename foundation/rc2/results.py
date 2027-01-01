"""Offline, paired analysis of frozen results. All contrasts retain losses."""

import json, gzip, sys, math
from pathlib import Path
from statistics import mean, stdev

p = Path(__file__).resolve().parent
r = p / "results"


def get(name):
    f = r / name
    return json.loads(
        gzip.decompress(f.read_bytes()) if f.suffix == ".gz" else f.read_bytes()
    )


def put(name, obj):
    f = r / name
    if f.exists():
        assert get(name) == obj
    else:
        f.write_text(json.dumps(obj, sort_keys=True, indent=1) + "\n")


def ci(seq):
    x = list(seq)
    delta = (
        {6: 2.571, 64: 1.999, 128: 1.979, 256: 1.970, 512: 1.965}[len(x)]
        * stdev(x)
        / math.sqrt(len(x))
    )
    m = mean(x)
    return [round(t, 5) for t in (m, m - delta, m + delta)]


def point(x):
    return 50 + sum(x) * 25


def effects(raw):
    vals = list(map(mean, raw))
    return dict(
        openings=ci(map(mean, zip(*raw, strict=True))),
        fits=ci(vals),
        each=vals,
        build=ci(raw[0]),
    )


def compare(u, v):
    pairs = [
        (x, y)
        for a, b in zip(u, v, strict=True)
        for t, s in zip(a, b, strict=True)
        for x, y in zip(t, s, strict=True)
    ]
    return dict(
        **effects(
            [
                [point(t) - point(s) for t, s in zip(a, b, strict=True)]
                for a, b in zip(u, v, strict=True)
            ]
        ),
        wins=sum(x == 1 for x, y in pairs),
        losses=sum(x == -1 for x, y in pairs),
        gained=sum(x == 1 and y != 1 for x, y in pairs),
        lost=sum(x != 1 and y == 1 for x, y in pairs),
        retained=sum(x == y == 1 for x, y in pairs),
    )


def scores(rows, ref):
    raw = {a: [[[t[1] for t in v[a]] for v in fit] for fit in rows] for a in rows[0][0]}
    results = {}
    for a, u in raw.items():
        results[a] = dict(
            **effects([list(map(point, b)) for b in u]),
            delta=compare(u, raw[ref]),
            changes=sum(t[2] for fit in rows for v in fit for t in v[a]),
        )
    return raw, results


def othello():
    local = []
    for j in range(3):
        rows = [get(f"o-exam{j}-{h}.gz") for h in range(6)]
        raw, results = scores(rows, "rc")
        contrasts = {}
        for a, b in [
            ("destination", "generic"),
            ("destination", "rc"),
            ("generic", "rc"),
            ("acquired", "fixed"),
            ("joint", "fixed"),
            ("fixed", "fixed1"),
            ("acquired", "acquired1"),
        ]:
            v = compare(raw[a], raw[b])
            if "reset-" + a in raw and "reset-" + b in raw:
                v["revert"] = compare(raw["reset-" + a], raw["reset-" + b])
                v["interaction"] = effects(
                    [
                        [
                            point(a1) - point(b1) - point(a0) + point(b0)
                            for a1, b1, a0, b0 in zip(*z, strict=True)
                        ]
                        for z in zip(
                            raw[a],
                            raw[b],
                            raw["reset-" + a],
                            raw["reset-" + b],
                            strict=True,
                        )
                    ]
                )
            contrasts[a + "-" + b] = v
        put(f"o-results{j}.json", dict(arms=results, contrasts=contrasts))
        print(j, {k: round(d["openings"][0], 2) for k, d in results.items()})
        for k, v in contrasts.items():
            print(k, v["openings"], v["fits"], v.get("interaction", {}).get("openings"))
    for i, finisher in enumerate(("rc", "A")):
        for a in ["destination", "generic"]:
            losses = []
            wins = []
            for history in get("pred.gz"):
                losses.append(
                    mean(
                        mean(
                            ((p - y) / 2) ** 2
                            for p, y in zip(v["est"][a], v["y"][i], strict=True)
                        )
                        for v in history
                    )
                )
                wins.append(
                    mean(
                        50 + 50 * v["y"][i][v["est"][a].index(max(v["est"][a]))]
                        for v in history
                    )
                )
            local.append(
                dict(
                    finish=finisher,
                    model=a,
                    loss=ci(losses),
                    choice=ci(wins),
                    each=losses,
                )
            )
    print([(v["finish"], v["model"], v["loss"], v["choice"]) for v in local])
    put("pred.json", local)


def connect():
    order = get("c-alias.json")
    for j in range(2):
        games = [row for i in range(0, 256, 16) for row in get(f"c-exam{j}-{i}.gz")]
        for k, rival in enumerate(["arena", "home"]):
            raw, results = scores(
                [
                    [{a: row[k][code] for a, code in d.items()} for row in games]
                    for d in order
                ],
                "A",
            )
            put(f"c-{rival}{j}.json", results)
            print(j, rival, {k: round(d["openings"][0], 2) for k, d in results.items()})
            print(results["select"])


def guided():
    for clock in [2000, 5000]:
        games = [row for i in range(0, 64, 8) for row in get(f"g-{clock}-{i}.gz")]
        results = {}
        for a in ["1", "2", "3", "4", "5", "6"]:
            pairs = [v[a] for _, _, v in games]
            d = dict(score=ci(point([x[1] for x in pair]) for pair in pairs))
            for side, name in enumerate(["player", "reference"]):
                moves = [
                    row
                    for pair in pairs
                    for seat, v in enumerate(pair)
                    for i, row in enumerate(v[2])
                    if i % 2 == (seat ^ side) and v[0][2 * i : 2 * i + 2] != "40"
                ]
                d[name] = dict(
                    n=len(moves),
                    us=mean(row[2] for row in moves),
                    cpu=sum(row[2] for row in moves) / 1e6,
                    sims=mean(row[0] for row in moves),
                    calls=mean(row[1] for row in moves),
                    searches=sum(row[0] > 0 for row in moves),
                )
            results[a] = d
            print(
                clock,
                a,
                d["score"],
                *(round(d["player"][k], 2) for k in ("us", "sims", "calls")),
                round(d["reference"]["us"], 2),
            )
        put(f"g-{clock}.json", results)


if __name__ == "__main__":
    for job in sys.argv[1:] or ["othello", "connect", "guided"]:
        globals()[job]()
