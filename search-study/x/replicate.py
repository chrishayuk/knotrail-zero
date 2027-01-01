"""Repeat on newly generated teaching, calibration and qualification streams."""

from followup import exam, prior, dst
from timing import enumerate_paths, models
from inputs import (
    out,
    lab,
    cpu,
    read,
    put,
    sha,
    identity,
    key,
    source,
    generate,
    reserve,
)
from branches import decide, arena, design, proposal

rep = out / "replication"
rep.mkdir(exist_ok=True)
shift = 20000000


def exclude():
    seen = prior()
    for h in range(12):
        for r in read(dst / f"splice-{h}.gz"):
            for _, a, b in r["roots"]:
                seen.add(key(a, b))
    for f in [*exam.glob("duel-*.gz"), exam / "end.json.gz"]:
        for _, a, b in read(f):
            seen.add(key(a, b))
    return seen


def train(h, lessons):
    entry = source(h)["hist"][-1]["terms"]
    terms = entry
    pending = None
    rounds = []
    for j, r in enumerate(lessons):
        rec, _ = proposal(h, design(h, shift + j, r), terms)
        items = {"entry": entry, "defer": terms, "defer+": rec["trial"]["terms"]}
        if pending:
            items["waiting"] = pending["terms"]
        games = arena(h, items, r["private"])
        choice = decide(j, "defer", rec, games["scores"], pending)
        prior = identity(terms)
        if choice["take"] is not None:
            terms = items["waiting"]
        pending = (
            dict(first=choice["first"], terms=items["defer+"])
            if choice["offer"] == "suspended"
            else None
        )
        rounds.append(
            dict(
                proposals={prior: rec},
                decisions=dict(defer=choice),
                games=games,
                after=identity(terms),
            )
        )
    return dict(
        rounds=rounds,
        paths=enumerate_paths(h, rounds, lessons, terms, shift),
        final=terms,
    )


if __name__ == "__main__":
    seen = exclude()
    costs = []
    for h in range(12):
        f = lab / f"rep-{h}.json"
        a = rep / f"input-{h}.gz"
        if not f.exists():
            t = cpu()
            put(a, generate(h, seen, shift))
            u = cpu()
            s = train(h, read(a))
            models(h, s["paths"], s["final"])
            put(rep / f"run-{h}.gz", s)
            put(f, dict(collection=u - t, train=cpu() - u))
        else:
            reserve(a, seen)
        costs.append(read(f))
        print(h, flush=True)
    if not (rep / "cpu.json").exists():
        put(rep / "cpu.json", costs)
    files = [*rep.glob("input-*.gz"), *rep.glob("run-*.gz")]
    assert len(files) == 24
    put(rep / "lock.json", {f.name: sha(f.read_bytes()) for f in files})
