"""Fixed removals and restricted refits on the exact X opportunities."""

import sys, subprocess, tempfile, json
from pathlib import Path
from functools import lru_cache
import numpy as np

sys.path.insert(0, "search-study/x")
from replicate import exclude as exclude, rep as rep, reserve as reserve
from reconstruct import restore
from inputs import (
    out as old,
    read,
    put,
    identity,
    sha,
    source as source,
    write_panel,
    samples as samples,
    cpu,
    key as key,
)
from measure import interval as interval

out = Path("search-study/xi/results")
work = Path("work/xi")
for d in [out, work]:
    d.mkdir(exist_ok=True, parents=True)
modes = ("frozen", "refit")
program = work / "port/masks"


@lru_cache(1)
def original(h):
    for name in (f"lesson-{h}.gz", f"study-{h}.gz"):
        assert sha((old / name).read_bytes()) == read(old / "lock.json")[name]
    return (
        restore(h),
        read(old / f"study-{h}.gz")["rounds"],
        read(old / f"lesson-{h}.gz"),
        read(old / f"proof-{h}.gz"),
    )


def offer(h, j):
    policies, logs, lessons, _ = original(h)
    terms = policies["predict" + str(j) if j else "entry"]
    rec = logs[j]["proposals"][identity(terms)]
    block = rec["trial"]["terms"][-8:]
    assert all(t[3:5] == [-1, 0] for t in block)
    assert rec["trial"]["terms"] == policies[f"predict+{j}"]
    return terms, block, lessons[j], logs[j]["decisions"]["predict"]["take"] is not None


def panel(h, terms, block, d):
    f = Path(d) / "panel"
    models = {"old": terms}
    for i, t in enumerate(block):
        models[i] = terms + [[9000 + i, *t[1:5], 1]]
    write_panel(h + 1, models, f)
    return f


def fitted(f, lesson, block):
    body = "".join(
        " ".join(map(str, [a, b, *vis])) + "\n"
        for (_, a, b), vis in zip(
            lesson["examples"][:120], lesson["labels"][:120], strict=True
        )
    )
    lines = subprocess.check_output(
        [program, f, "fit"], input=body, text=True
    ).splitlines()
    weights = [json.loads(v) for v in lines]
    assert len(weights) == 256 and weights[0] == [0] * 8
    assert weights[-1] == [v[-1] for v in block], (weights[-1], block)
    return weights


def frozen(block):
    return [
        [t[-1] if m & (1 << k) else 0 for k, t in enumerate(block)] for m in range(256)
    ]


def effective(block, w):
    keys = [tuple(t[1:4]) for t in block]
    result = [0] * len(w)
    for i, v in enumerate(w):
        result[keys.index(keys[i])] += v
    return tuple(result)


def append(terms, block, w):
    return terms + [
        [9000 + i, *t[1:5], v]
        for i, (t, v) in enumerate(zip(block, w, strict=True))
        if v
    ]


def execute(f, block, weights, roots, command):
    uniq = {}
    order = []
    for v in weights:
        w = effective(block, v)
        order.append(uniq.setdefault(w, len(uniq)))
    wf = f.with_name("weights")
    wf.write_text("".join(" ".join(map(str, w)) + "\n" for w in uniq))
    body = "".join(f"{a} {b}\n" for _, a, b in roots)
    raw = subprocess.check_output([program, f, command, wf], input=body.encode())
    data = np.frombuffer(raw, dtype=np.uint8).reshape(len(roots), len(uniq) + 1)
    assert (data[:, -1] == 10).all()
    values = data[:, :-1].T[order] - 48
    assert int(values.max()) <= (1 if command == "wins" else 4)
    if command == "wins":
        return [
            row.tobytes().hex()
            for row in np.packbits(values, axis=1, bitorder="little")
        ]
    assert (values[0] == 2).all()
    return ["".join(str(int(c)) for c in v) for v in values]


def decode(x):
    return int.from_bytes(bytes.fromhex(x), "little")


def original_wins(p, name):
    k = p["names"].index(name) * 2 + 1
    return sum(1 << i for i, (_, z) in enumerate(p["rows"]) if z[k] == 1)


def process(h, j, roots):
    terms, block, lesson, taken = offer(h, j)
    t = cpu()
    with tempfile.TemporaryDirectory(dir=work) as d:
        f = panel(h, terms, block, d)
        ws = frozen(block) + fitted(f, lesson, block)
        u = cpu()
        wins = execute(f, block, ws, roots, "wins")
        v = cpu()
        pairs = execute(f, block, ws, lesson["private"], "duels")
    p = original(h)[3]
    assert decode(wins[0]) == original_wins(p, "predict" + str(j) if j else "entry")
    assert decode(wins[255]) == original_wins(p, f"predict+{j}")
    for a, b in [(0, 256), (255, 511)]:
        assert wins[a] == wins[b] and pairs[a] == pairs[b]
    rec = dict(
        h=h,
        j=j,
        accepted=taken,
        parent=identity(terms),
        block=block,
        weights=ws[256:],
        wins=wins,
        pairs=pairs,
    )
    return rec, dict(fit=u - t, proof=v - u, play=cpu() - v)


def main():
    roots = read(old / "end.json.gz")
    costs = []
    for h in range(12):
        results = []
        for j in range(10):
            f = work / f"lattice-{h}-{j}.gz"
            if not f.exists():
                put(f, process(h, j, roots))
            data, c = read(f)
            costs.append(c)
            results.append(data)
            print(h, j, round(sum(c.values()), 3), flush=True)
        put(out / f"lattice-{h}.gz", results)
    if not (out / "cpu.gz").exists():
        put(out / "cpu.gz", costs)
    put(
        out / "lattice-lock.json",
        {f.name: sha(f.read_bytes()) for f in out.glob("lattice-*.gz")},
    )


if __name__ == "__main__":
    main()
