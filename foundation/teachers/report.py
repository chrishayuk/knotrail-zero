"""Offline independent archive analysis. Uses only standard Python and Rust grid replay."""

import sys, json, gzip, hashlib, math, tempfile, subprocess
from pathlib import Path
from statistics import mean, stdev
from collections import Counter

home = Path(__file__).resolve().parent
sys.path.insert(0, str(home.parent / "gap"))
from audit import key, score, get as prior

root = home / "results"


def get(s):
    return prior(s, root)


def interval(v):
    v = list(v)
    w = {6: 2.571, 128: 1.979, 256: 1.970}[len(v)] * stdev(v) / math.sqrt(len(v))
    return [round(x, 5) for x in (mean(v), mean(v) - w, mean(v) + w)]


def diff(a, b):
    return interval(x - y for x, y in zip(a, b, strict=True))


def outcome(z):
    return [sum(y == c for pair in z for _, y in pair) for c in [1, 0, -1]]


exam = prior("labels", home.parent / "direct" / "results")
actions = get("class")
actions["long"] = get("long-class")
best = [max(x for x in y if x is not None) for _, _, _, y in exam]


def vals(m):
    v = [y[a] for a, (_, _, _, y) in zip(m, exam, strict=True)]
    assert None not in v
    return v


base = vals(actions["direct"])
assert actions["direct"] == [row[2][1] for row in exam]


def quality(m, idx, teacher=None):
    v = vals(m)
    c = Counter()
    for i in idx:
        b = best[i]
        a = v[i]
        c["n"] += 1
        c["correct"] += a == b
        c["missed_win"] += b == 1 and a < 1
        c["repair"] += base[i] < b == a
        c["spoil"] += base[i] == b > a
        c["downgrade"] += max(0, b - a)
        if teacher is not None:
            good = exam[i][-1][teacher[i]] == b
            c["agreed"] += teacher[i] == m[i]
            c["teacher_only"] += good and a != b
            c["student_only"] += not good and a == b
            c["both_bad"] += not good and a != b
            c["opportunity"] += good and base[i] != b
            c["captured"] += good and base[i] != b and a == b
    return dict(c)


def groups():
    yield "all", range(len(exam))
    yield "middle", [i for i, z in enumerate(exam) if 8 <= len(z[0]) // 2 <= 19]
    yield "odd_middle", [
        i
        for i, z in enumerate(exam)
        if 8 <= len(z[0]) // 2 <= 19 and key(list(bytes.fromhex(z[0]))[:6]) % 2
    ]
    yield "exclude_previous", [i for i, z in enumerate(exam) if not z[1]]


def teachers():
    games = get("teacher")["games"]
    games["long"] = get("long")
    stats = {
        k: dict(
            estimate=interval(score(g)),
            wdl=outcome(g),
            vsDirect=diff(score(g), score(games["direct"])),
            vsTen=diff(score(g), score(games["ten"])),
        )
        for k, g in games.items()
    }
    stats["long"]["vsGuided"] = diff(score(games["long"]), score(games["guided"]))
    return dict(
        competition=stats,
        accuracy={
            part: {k: quality(v, idx) for k, v in actions.items()}
            for part, idx in groups()
        },
    )


def signal():
    stats = {}
    for j, k in enumerate(["guided", "long"], 1):
        c = Counter()
        for row in get("signals"):
            i = row[0]
            lead, soft = row[j]
            assert actions[k][i] == lead
            allowed = [a for a, s in enumerate(soft) if s == max(soft)]
            y = exam[i][-1]
            first = max((3, 2, 4, 1, 5, 0, 6), key=soft.__getitem__)
            b = best[i]
            c["n"] += 1
            c["hard_correct"] += y[lead] == b
            c["soft_correct"] += y[first] == b
            c["ties"] += len(allowed) > 1
            c["excluded"] += lead not in allowed
            c["any"] += any(y[m] == b for m in allowed)
            c["all"] += all(y[m] == b for m in allowed)
            c["repair"] += y[lead] != b == y[first]
            c["damage"] += y[lead] == b != y[first]
        stats[k] = dict(c)
    return stats


def details(k, h):
    return get("graphs" + str(h))[k] if k not in ["narrow", "high"] else get(k + str(h))


def students():
    sel = get("selection")
    assert sel["arm"] == max(
        ["guided", "ten", "deep"], key=lambda k: mean(sel["dev"][k])
    )
    out = {}
    for k, t in [
        ("ten", "ten"),
        ("deep", "deep"),
        ("guided", "guided"),
        ("same", "ten"),
        ("high", "long"),
        ("narrow", "ten"),
    ]:
        d = [details(k, h) for h in range(6)]
        dev = [mean(score(x["dev"])) for x in d]
        counts = []
        costs = []
        for h, x in enumerate(d):
            md = x["manifest"]
            assert all(int(z) % 2 == 0 for z in md["groups"])
            if k in sel["dev"]:
                assert sel["pins"][h][k] == x["pin"]
                assert dev == sel["dev"][k]
                for path, sha in md["recipe"].items():
                    assert (
                        hashlib.sha256(
                            (home.parents[1] / path).read_bytes()
                        ).hexdigest()
                        == sha
                    )
                assert md["labels"] == get("fit" + str(h))[k]["labels"]
                counts.append(md["n"])
                costs.append(get("cost" + str(h))[k])
            else:
                assert (
                    md["programme"]
                    == hashlib.sha256((home / "strong.py").read_bytes()).hexdigest()
                )
                counts.append(512)
                costs.append(json.loads((root / (k + str(h) + ".json")).read_text()))
        rows = [get("actions" + str(h))[k] for h in range(6)]
        q = {}
        for part, idx in groups():
            v = [quality(x, idx, actions[t]) for x in rows]
            q[part] = {f: mean(row[f] for row in v) for f in v[0]}
        out[k] = dict(
            teacher=t,
            positions=counts,
            cpu=[sum(v) for v in zip(*costs)],
            mean_cost=mean(map(sum, costs)),
            dev=interval(dev),
            assessment=q,
            probes=sum(x["probes"] for x in d),
            storage=[min(x["bytes"] for x in d), max(x["bytes"] for x in d)],
        )
    return out


def internal(tag):
    z = get(tag)
    out = {}
    for k in z["games"][0]:
        scores = [score(row[k]) for row in z["games"]]
        out[k] = dict(
            designated=interval(scores[0]),
            mean=interval(map(mean, zip(*scores))),
            by_fit=interval(map(mean, scores)),
            individual=list(map(mean, scores)),
        )
    out["old"] = interval(score(z["old"]))
    out["change"] = diff(
        map(mean, zip(*(score(r["new"]) for r in z["games"]))), score(z["old"])
    )
    return out


def verify():
    log = []
    seen = set()

    def ingest(roots):
        for r in roots:
            k = key(r)
            assert len(r) == 6 and k % 2 and k not in seen
            seen.add(k)

    def add(roots, g):
        for s, pair in zip(roots, g, strict=True):
            log.append("R " + bytes(map(int, s)).hex())
            assert len(pair) == 2
            for seat, (end, val) in enumerate(pair):
                log.append(
                    "G " + bytes(map(int, end)).hex() + " " + str(val * (-1) ** seat)
                )

    direct = home.parent / "direct" / "results"
    dev = prior("dev", direct)
    ingest(dev)
    for t in ["hold", "native", "scale"]:
        ingest(prior(t, direct)["roots"])
    for t in ["hold", "screen"]:
        ingest(prior(t)["roots"])
    a = get("teacher")
    ingest(a["roots"])
    for games in [*a["games"].values(), get("long")]:
        add(a["roots"], games)
    for h in range(6):
        for k in ["guided", "same", "ten", "deep", "high", "narrow"]:
            add(dev, details(k, h)["dev"])
    for tag in ["hold", "external"]:
        if not (root / (tag + ".gz")).exists():
            continue
        panel = get(tag)
        ingest(panel["roots"])
        assert panel["arm"] == get("selection")["arm"]
        for row in panel["games"]:
            for g in row.values():
                add(panel["roots"], g)
        add(panel["roots"], panel["old"])
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "check"
        subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "-O",
                home.parent / "rc2" / "cscan.rs",
                "-o",
                exe,
            ],
            check=True,
        )
        return json.loads(
            subprocess.check_output([exe], text=True, input="\n".join(log) + "\n")
        )


if __name__ == "__main__":
    data = dict(
        teachers=teachers(),
        signal=signal(),
        students=students(),
        hold=internal("hold"),
        verified=verify(),
    )
    h = data["hold"]
    admitted = (
        min(h["new"]["mean"][0], h["new"]["designated"][0], h["versus"]["mean"][0]) > 50
    )
    assert admitted == (root / "external.gz").exists()
    if admitted:
        data["external"] = internal("external")
    path = root / "summary.json"
    if path.exists():
        assert json.loads(path.read_text()) == data
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
    print(
        "Verified",
        data["verified"],
        "Candidate",
        get("selection")["arm"],
        h,
        "External screen",
        admitted,
    )
