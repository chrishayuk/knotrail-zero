"""Frozen assessment. No calls to begin, acquire or change."""

from functools import lru_cache
from random import Random
import statistics
import hashlib
import subprocess
import json
from train import cycle
from world import (
    lab,
    write,
    load,
    names,
    key,
    new,
    advance,
    moves,
    replay,
    sample,
    evidence,
    teach,
    choose,
    context,
    outcome,
    ask,
    Path,
)


def candidate(program, features):
    active = []
    switch = False
    for e in program["entries"]:
        r = e["rule"]
        parent = r["parent"]
        hit = (
            e["accepted"]
            and (parent is None or active[parent])
            and ((features[r["feature"]] > r["cut"]) == r["above"])
        )
        active.append(hit)
        if hit and e["authority"]["execution"]:
            switch = r["challenge"]
    return int(switch)


@lru_cache(200000)
def alternatives(g, b, path):
    a = [choose(g, b, path, k) for k in (0, 1)]
    return a, context(g, b, path, a) if a[0] != a[1] else None


def act(g, b, path, program):
    a, x = alternatives(g, b, path)
    if x is not None and isinstance(program, list):
        return a[int(all(candidate(m, x) for m in program))]
    return a[0] if x is None else a[1 if program is None else candidate(program, x)]


def prove(g, b, path, policy, ours):
    opts = moves(g, b)
    if not opts:
        return outcome(g, b) == (1 if ours else -1)
    if ours:
        a = act(g, b, path, policy)
        return prove(g, advance(g, b, a), path + (a,), policy, False)
    return all(prove(g, advance(g, b, a), path + (a,), policy, True) for a in opts)


def match(g, b, root, model, other, i, seat):
    path = root
    while moves(g, b):
        if len(path) % 2 == seat:
            a = act(g, b, path, model)
        elif other == "direct":
            a = choose(g, b, path, 0)
        elif other == "arena":
            row = ask(
                ["work/iii/external"],
                "0 0 " + "".join(map(str, path)),
                "work/cup/check",
            ).split()
            a = max(moves(g, b), key=lambda m: float(row[m + 1]))
        elif other == "uct300" and moves(g, b) != (64,):
            side, opp = [sum(1 << j for j, c in enumerate(b) if c == t) for t in "BW"]
            q = f"{side} {opp} uct {813200000+i*1000+len(path)} {len(path)} 300"
            a = int(ask(["work/othello/zero-othello"], q).split()[0])
        else:
            a = choose(g, b, path, 2, 813200000 + i * 1000 + len(path))
        assert a in moves(g, b)
        b = advance(g, b, a)
        path += (a,)
    v = outcome(g, b) * (-1) ** (seat + len(path))
    line = "".join(map(str, path)) if g == "c" else bytes(path).hex()
    assert int(ask(["work/cup/audit"], g + " " + line)) == v * (-1) ** seat
    return [line, v]


def interval(xs):
    m = statistics.mean(xs)
    w = 1.96 * statistics.stdev(xs) / len(xs) ** 0.5
    return [round(x, 5) for x in (m, m - w, m + w)]


def tournament(g, models, starts):
    for rival in ("direct", "uct100", "arena" if g == "c" else "uct300"):
        scores = {}
        records = {}
        for name, model in models.items():
            games = [
                [match(g, b, path, model, rival, i, seat) for seat in (0, 1)]
                for i, (path, b) in enumerate(starts)
            ]
            v = [50 + 25 * sum(z for p, z in pair) for pair in games]
            scores[name] = dict(
                score=interval(v),
                delta=interval(
                    [
                        x - y
                        for x, y in zip(
                            v, scores.get("base", {}).get("pairs", v), strict=True
                        )
                    ]
                ),
                pairs=v,
            )
            records[name] = games
        write(lab / f"{g}-{rival}.gz", records)
        print(g, rival, [z["score"][0] for z in scores.values()], flush=True)
        yield rival, scores


def accuracy(models):
    raw = Path("work/crossover/pons.json").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
    )
    rows = json.loads(raw)["positions"]
    choices = {name: [] for name in models}
    for row in rows:
        path = tuple(map(int, row["moves"]))
        b = replay("c", path)
        for k, m in models.items():
            move = act("c", b, path, m)
            choices[k].append(move)
    ref = dict(
        r.split()
        for r in Path("results/championship2/positions.txt").read_text().splitlines()
    )
    assert "".join(map(str, choices["base"])) == ref["iii-direct"]
    assert "".join(map(str, choices["alternative"])) == ref["pooled-3"]
    hits = {
        name: {
            i
            for i, (m, r) in enumerate(zip(seq, rows, strict=True))
            if r["scores"][m] >= 0 and (max(r["scores"]) <= 0 or r["scores"][m] > 0)
        }
        for name, seq in choices.items()
    }
    return {
        k: dict(
            correct=len(v), gain=sorted(v - hits["base"]), loss=sorted(hits["base"] - v)
        )
        for k, v in hits.items()
    }


def assess(g):
    seen, blocked = evidence(g)
    rng = Random(813100 + int(g == "o"))

    def draw(mode):
        path, b = sample(g, rng, seen, blocked, mode)
        seen.add(key(g, b))
        return path, b

    starts = [draw(6 if g == "c" else 8 + 8 * (j % 2)) for j in range(64)]
    ends = [draw("end") for j in range(128)]
    test = teach(g, rng, 256, seen, blocked, g + "/independent")
    write(lab / (g + "-test.gz"), test)
    write(
        lab / (g + "-boards.json"),
        dict(starts=[s for s, _ in starts], ends=[s for s, _ in ends]),
    )
    models = {"base": dict(game=names[g], entries=[]), "alternative": None}
    cache = {}

    def guarantees(m):
        k = json.dumps(m, sort_keys=True)
        if k not in cache:
            cache[k] = {
                i for i, (path, b) in enumerate(ends) if prove(g, b, path, m, True)
            }
        return cache[k]

    base = guarantees(models["base"])
    report = {"original": sorted(base), "alternative": sorted(guarantees(None))}
    for label in [f"{g}{j}{tag}" for tag in ("", "-net") for j in range(3)]:
        fit = load(lab / (label + ".json"))
        before = base
        known = base
        track = []
        for step, model in zip(fit["steps"], fit["models"][1:], strict=True):
            obs = cycle.check(lab / label / "state", test, step["revision"])
            assert obs["program"] == model
            actual = [
                r["actions"][candidate(model, r["features"])] for r in test["rows"]
            ]
            assert cycle.digest(bytes(actual)) == obs["actions_sha256"]
            after = guarantees(model) if step["accepted"] else before
            track.append(
                dict(
                    accepted=step["accepted"],
                    wins=sorted(after),
                    lost=sorted(before - after),
                    novel=sorted(after - known),
                    recovered=sorted((after - before) & known),
                    lost_original=sorted(base - after),
                    continuations=obs["qualification"],
                )
            )
            known = known | after
            before = after
        report[label] = track
        models[label] = fit["models"][-1]
        print(
            label,
            "original",
            len(base),
            "final",
            len(before),
            "new",
            len(before - base),
            "lost",
            len(base - before),
            flush=True,
        )
    report["matches"] = dict(tournament(g, models, starts))
    if g == "c":
        report["pons"] = accuracy(models)
    write(lab / (g + "-assessment.json"), report)


if __name__ == "__main__":
    hashes = {
        f"{g}{j}{tag}": hashlib.sha256(
            (lab / f"{g}{j}{tag}.json").read_bytes()
        ).hexdigest()
        for g in names
        for tag in ("", "-net")
        for j in range(3)
    }
    write(lab / "frozen.json", hashes)
    for g in names:
        assess(g)
