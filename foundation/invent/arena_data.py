"""Generate disjoint roots, retaining complete paired terminal lines."""

import sys, gzip, json, hashlib
from pathlib import Path
from functools import lru_cache
from random import Random

sys.path.insert(0, "foundation/two")
import world as w

out = Path("foundation/invent/results")
tmp = Path("work/invent")
old = Path("foundation/two/results")
load = w.load
write = w.write


def digest(x):
    return hashlib.sha256(
        json.dumps(x, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def exclude(g):
    seen = set()
    for i in range(3):
        for block in load(old / f"{g}{i}.gz").values():
            for r in block["rows"]:
                seen.add(w.key(g, w.replay(g, bytes.fromhex(r["id"]))))
    for panel in load(old / f"{g}-boards.json").values():
        seen.update(w.key(g, w.replay(g, p)) for p in panel)
    with gzip.open(f"foundation/cup/results/{g}.jsonl.gz") as f:
        for s in json.loads(next(f))["roots"]:
            b = w.position(s) if g == "c" else w.replay(g, bytes.fromhex(s))
            seen.add(w.key(g, b))
    if g == "o":
        for line in (
            Path("foundation/cup/results/endgames.jsonl").read_text().splitlines()
        ):
            seen.add(w.key(g, w.replay(g, bytes.fromhex(json.loads(line)[0]))))
    return seen


@lru_cache(250000)
def choice(g, b, p, k):
    return w.choose(g, b, p, k)


@lru_cache(180000)
def offer(g, b, p):
    a, b1 = [choice(g, b, p, k) for k in (0, 1)]
    return (a, b1), None if a == b1 else tuple(w.context(g, b, p, [a, b1]))


def line(g, b, p, a):
    trace = []
    while True:
        trace.append(a)
        b = w.advance(g, b, a)
        p = p + (a,)
        if not w.moves(g, b):
            return bytes(trace).hex(), (-1) ** len(trace) * w.outcome(g, b)
        a = choice(g, b, p, 0)


def sample(g, rng, seen, mode):
    p, b = w.sample(g, rng, seen, set(), mode)
    k = w.key(g, b)
    assert k not in seen
    seen.add(k)
    return p, b


def batch(g, rng, seen):
    rows = []
    for _ in range(5000):
        p, b = sample(g, rng, seen, "teach")
        actions, x = offer(g, b, p)
        if x is None:
            continue
        rows.append(
            dict(
                path=bytes(p).hex(),
                x=list(x),
                lines=[line(g, b, p, a) for a in actions],
            )
        )
        if len(rows) == 64:
            return rows
    raise RuntimeError("insufficient disagreements")


def collect(name, g, seed, previous):
    seen = exclude(g)
    for other in previous:
        seen.update(roots(other, g))
    for i in range(6):
        f = out / f"{name}{i}.gz"
        rng = Random(seed * 10 + i)
        if f.exists():
            record = load(f)
            assert record["seed"] == seed * 10 + i
        else:
            record = dict(
                seed=seed * 10 + i, batches=[batch(g, rng, seen) for _ in range(3)]
            )
            write(f, record)
        # Subsequent independent streams exclude only admitted teaching roots.
        seen = exclude(g)
        for other in previous:
            seen.update(roots(other, g))
        for j in range(i + 1):
            for rows in load(out / f"{name}{j}.gz")["batches"]:
                for r in rows:
                    key = w.key(g, w.replay(g, bytes.fromhex(r["path"])))
                    assert key not in seen
                    seen.add(key)
        print(name, i, digest(record)[:12], flush=True)


def roots(name, g):
    return {
        w.key(g, w.replay(g, bytes.fromhex(r["path"])))
        for i in range(6)
        for batch in load(out / f"{name}{i}.gz")["batches"]
        for r in batch
    }


if __name__ == "__main__":
    if sys.argv[1] == "source":
        collect("source", "o", 917001, [])
    else:
        assert (out / "prior.json").exists()
        collect("o", "o", 917002, ["source"])
        collect("c", "c", 917003, [])
