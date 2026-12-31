"""Acquire conditional rewrites from paired consequences. Run from the Zero root."""

from arena_data import out, tmp, old, load, write, digest
import sys, json, subprocess, tempfile, itertools
from pathlib import Path

sys.path.insert(0, "foundation/two")
from assess import candidate

sys.path.insert(0, "foundation/alpha")
from consumer import item, reopen, use

triples = list(itertools.product(range(2), repeat=3))
same = [0, 1, 2]
catalogue = [list(w) for w in itertools.permutations(same)][1:]


def truth(w):
    i, j, k = w or same
    return [v[j] if v[i] else v[k] for v in triples]


def delta(row):
    return row["lines"][1][1] - row["lines"][0][1]


def tests(rows):
    for a in [0, 1]:
        yield [-1, 0, a]
    for i in range(15):
        for t in sorted({r["x"][i] for r in rows})[:-1]:
            for a in [0, 1]:
                yield [i, t, a]


def test(t, x):
    i, c, a = t
    return a if i < 0 or x[i] > c else 1 - a


def inner(model, x):
    hits = []
    v = 0
    for e in model["entries"]:
        r = e["rule"]
        p = r["parent"]
        hit = (
            e["accepted"]
            and (p is None or hits[p])
            and ((x[r["feature"]] > r["cut"]) == r["above"])
        )
        hits.append(hit)
        if e is model["entries"][-1]:
            assert e["accepted"] and e["authority"]["execution"]
            return int(hit), int(r["challenge"]), v
        if hit and e["authority"]["execution"]:
            v = int(r["challenge"])


def bits(s, x):
    g, y, z = inner(s["model"], x)
    if s["cue"]:
        y, z = [test(t, x) for t in s["branches"]]
    return 4 * g + 2 * y + z


def targets(name):
    return (
        [("o", 0, 0), ("o", 0, 2), ("o", 0, 8), ("o", 1, 1), ("o", 1, 8)]
        if name == "source"
        else [(name, 2, int(name == "c"))]
    )


def prepare(name, prefix=None, n=6):
    prefix = prefix or name
    specs = []
    episodes = []
    for h in range(n):
        fit, nom, check = load(out / f"{prefix}{h}.gz")["batches"]
        for g, i, k in targets(name):
            m = load(old / f"{g}{i}-net.json")["models"][k + 1]
            for cue in [0, 1]:
                s = dict(
                    game=g, source=[i, k], history=h, model=m, cue=cue, branches=[]
                )
                if cue:
                    for guard in [1, 0]:
                        group = [r for r in fit if inner(m, r["x"])[0] == guard]
                        t = max(
                            tests(group),
                            key=lambda t: sum(
                                test(t, r["x"]) * delta(r) for r in group
                            ),
                        )
                        s["branches"].append(t)
                labels = [0] * 16
                for start, rows in [(0, nom), (8, check)]:
                    for r in rows:
                        b = bits(s, r["x"])
                        if not cue:
                            assert truth(None)[b] == candidate(m, r["x"])
                        labels[start + b] += delta(r)
                episodes.append(
                    dict(
                        vocabulary="zero_mux",
                        cue=cue,
                        shared=True,
                        salt=len(specs),
                        inputs=triples * 2,
                        labels=labels,
                    )
                )
                specs.append(s)
    return specs, episodes


def pick(ep, order):
    def gain(w, start):
        return sum(
            (a - b) * n
            for a, b, n in zip(truth(w), truth(None), ep["labels"][start : start + 8])
        )

    candidates = [catalogue[i] for i in order]
    w = max([None] + candidates, key=lambda w: gain(w, 0))
    screen = gain(w, 8) if w else None
    return (
        w if screen and screen > 0 else None,
        screen,
        [gain(x, 0) for x in candidates],
    )


def call(path, **req):
    ans = json.loads(
        subprocess.check_output(
            ["target/debug/zero-invent-transform", path],
            input=json.dumps(req) + "\n",
            text=True,
        )
    )
    assert ans["ok"], ans.get("error")
    ans.pop("us", None)
    return ans


def run(db, episodes, policy, limit, prior=None):
    result = call(
        db,
        op="fit",
        episodes=episodes,
        policy=policy,
        limit=limit,
        prior=prior,
        seed=917000,
    )
    rows = call(db, op="read", pin=result["pin"], inputs=triples)["rows"]
    for ep, rec, row in zip(episodes, result["episodes"], rows, strict=True):
        w, check, gains = pick(ep, rec["rank"][:limit])
        assert (
            rec["selected"] == w
            and rec["screen"] == check
            and [t["gain"] for t in rec["trials"]] == gains
        )
        assert row["protected"] == truth(None) and row["answers"] == truth(w)
    return result


def source(folder):
    specs, episodes = prepare("source")
    result = run(folder / "source", episodes, "teach", 5)
    sets = [load(out / f"source{h}.gz")["batches"] for h in range(6)]
    scope = "invent-zero/paired-conditional/discovery-only"
    record = item(
        dict(pin=result["pin"], library=result["library"]),
        scope,
        origins=[digest(rows) for b in sets for rows in b[:2]],
        checks=[digest(b[2]) for b in sets],
        execute=False,
        promote=True,
    )
    cold = reopen(folder / "history", [record])
    pin = use(cold["rows"][0], scope, "promote")["pin"]
    write(
        out / "source.gz",
        dict(specs=specs, episodes=episodes, result=result, history=cold),
    )
    write(
        out / "prior.json",
        dict(
            pin=pin, library=result["library"], record=digest(load(out / "source.gz"))
        ),
    )
    print("frozen", pin, sum(bool(r["selected"]) for r in result["episodes"]))
    return dict(path=str((folder / "source").resolve()), pin=pin)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        source(Path(d))
