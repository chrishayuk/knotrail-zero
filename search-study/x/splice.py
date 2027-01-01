"""Cross-branch transfers with separate screen and confirmation samples."""

import random
import shutil
import struct
import tempfile
from pathlib import Path
from reconstruct import check
from inputs import out, lab, arms, read, put, identity, source, sha, cpu, samples, key
from branches import design, initialise, arena, Repo, batch, compare

dst = out / "splice"
dst.mkdir(exist_ok=True)
policies = ["restricted", "pooled"]


def prior():
    seen = check()
    for h in range(12):
        for root in read(out / f"rank-{h}.gz")["rows"]:
            seen.add(key(*root[1:]))
    for f in [*out.glob("o-*.gz"), *out.glob("direct-*.gz"), out / "end.json.gz"]:
        for _, a, b in read(f):
            seen.add(key(a, b))
    return seen


def menu(r):
    selected = {}
    for m in arms:
        raw = r["proposals"][r["refs"][m]]["trial"]["terms"][-8:]
        assert len(raw) == 8 and all(t[3:5] == [-1, 0] for t in raw)
        block = [t[1:4] + [t[-1]] for t in raw]
        obj = selected.setdefault(identity(block), dict(block=block, origin=[]))
        obj["origin"].append(m)
    return {v["origin"][0]: v for v in selected.values()}


def append(terms, block):
    return terms + [
        [4000 + 2 * (len(terms) + i), a, b, g, 0, w]
        for i, (a, b, g, w) in enumerate(block)
    ]


def reopen(h, lesson, j, winner):
    data, coords, states = design(h, j, lesson)
    raw = initialise(data, [(a, b, -1) for a, b in coords], winner)
    with tempfile.TemporaryDirectory(dir=lab) as d:
        repo = Repo(d)
        shutil.copy2(lab / "learn", Path(d) / "learn")
        record = repo.start(raw)
        assert record == repo.sense("vi-show")
        assert [r[1:4] + [r[-1]] for r in record["terms"]] == [
            r[1:4] + [r[-1]] for r in winner
        ]
        raw_scores, _ = batch(h, {"winner": winner}, "scores", states)
        values = [int(v) for line in raw_scores for v in line.split()[1:]]
        assert sha(struct.pack(f"<{len(values)}i", *values)) == record["digest"]
    return dict(pin=record["pin"], digest=record["digest"], count=len(values))


def choose(p, moves, offset, scores):
    order = random.Random(112000000 + offset).sample(list(moves), len(moves))
    if p == "restricted":
        order = ["always"]
    delta = {m: compare(scores, p + "-" + m, p) for m in order}
    lead = max(order, key=lambda m: sum(delta[m][:16]))
    screen = sum(delta[lead][:16])
    confirm = sum(delta[lead][16:]) if screen > 0 else None
    return dict(
        lead=lead,
        screen=screen,
        confirm=confirm,
        take=lead if confirm and confirm > 0 else None,
    )


def acquire(h, groups):
    study = read(out / f"study-{h}.gz")
    entry = source(h)["hist"][-1]["terms"]
    active = {p: entry for p in policies}
    receipts = []
    for j, (r, lesson, roots) in enumerate(
        zip(study["rounds"], read(out / f"lesson-{h}.gz"), groups, strict=True)
    ):
        offers = menu(r)
        items = {"entry": entry, **active}
        for p in policies:
            for m, proposal in offers.items():
                items[p + "-" + m] = append(active[p], proposal["block"])
        g = arena(h, items, roots)
        actions = {}
        for p in policies:
            a = choose(p, offers, 100 * h + j, g["scores"])
            if a["take"]:
                active[p] = items[p + "-" + a["take"]]
                a["graph"] = reopen(h, lesson, j, active[p])
            a["after"] = identity(active[p])
            actions[p] = a
        receipts.append(dict(roots=roots, offers=offers, games=g, actions=actions))
    return receipts


if __name__ == "__main__":
    seen = prior()
    times = []
    for h in range(12):
        f = lab / f"splice-{h}.json"
        t = cpu()
        roots = [samples(False, 32, 111000000 + 100 * h + j, seen) for j in range(10)]
        if not f.exists():
            put(dst / f"splice-{h}.gz", acquire(h, roots))
            put(f, cpu() - t)
        times.append(read(f))
        print(h, flush=True)
    if not (dst / "cpu.json").exists():
        put(dst / "cpu.json", times)
    put(
        dst / "lock.json",
        {f.name: sha(f.read_bytes()) for f in dst.glob("splice-*.gz")},
    )
