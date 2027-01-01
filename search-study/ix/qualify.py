"""Assessment only. No score or case from this file is used to select the curriculum."""

from curriculum import (
    methods,
    out,
    work,
    read,
    put,
    sha,
    viii,
    source,
    apply,
    start,
    options,
    state,
    batch,
    samples,
)
from examiner import prior_keys, key, play, prove


def previous():
    seen = prior_keys()
    for base in [viii, viii / "exchange"]:
        for f in [base / "actions.gz", base / "end.json.gz", *base.glob("o-*.gz")]:
            for _, x, y in read(f):
                seen.add(key(x, y))
    for h in range(12):
        for lesson in read(viii / f"exchange/course-{h}.gz"):
            for _, a, b in lesson["traces"]:
                for r in a + b:
                    seen.add(key(r[1], r[2]))
    return seen


def panels():
    lock = read(out / "lock.json")
    assert len(lock) == 1 + len(methods) * 12
    for name, digest in lock.items():
        assert sha((out / name).read_bytes()) == digest
    seen = previous()
    print("prior keys", len(seen), flush=True)
    routes = set()
    for h in range(12):
        starts = {}
        for m in methods:
            for j, r in enumerate(read(out / f"{m}-{h}.gz")):
                if m == "replay":
                    continue
                assert starts.setdefault(j, r["paths"]) == r["paths"]
                for path, group in zip(r["paths"], r["routes"], strict=True):
                    for continuation in group:
                        routes.add((path, continuation))
    for path, suffix in sorted(routes):
        b = start()
        t = 0
        for a in bytes.fromhex(path):
            apply(b, "BW"[t % 2], a)
            t += 1
        for a in bytes.fromhex(suffix):
            if not options(b, "BW"[t % 2]):
                apply(b, "BW"[t % 2], 64)
                t += 1
            seen.add(key(*state(b, "BW"[t % 2])))
            apply(b, "BW"[t % 2], a)
            t += 1
    print("screened paths", len(routes), "total excluded", len(seen), flush=True)
    put(out / "end.json.gz", samples(True, 512, 92000001, seen))
    put(out / "ordinary.gz", samples(False, 256, 92000002, seen))
    for h in range(12):
        put(out / f"o-{h}.gz", samples(False, 16, 92001000 + h, seen))
    return seen


def models(h):
    items = {"entry": source(h)["hist"][-1]["terms"]}
    for m in methods:
        for j, r in enumerate(read(out / f"{m}-{h}.gz"), 1):
            items[m + str(j)] = r["fit"]["after"]["terms"]
    assert len(items) == 91
    return items


def evaluate(h):
    items = models(h)
    roots = read(out / "ordinary.gz")
    lines, cost = batch(h, items, "scores", [(a, b) for _, a, b in roots])
    decisions = []
    for row in lines:
        scores = list(map(int, row.split()[1:]))
        assert len(scores) % len(items) == 0
        decisions.append(
            [
                max(
                    range(len(scores) // len(items)),
                    key=lambda j: scores[len(items) * j + i],
                )
                for i in range(len(items))
            ]
        )
    put(out / f"choices-{h}.gz", dict(names=list(items), rows=decisions))
    proof = prove(h, items, out)
    games = play(
        h,
        items,
        out,
        read(out / f"o-{h}.gz"),
        ["entry"] + [m + "10" for m in methods],
        92010000 + 32 * h,
    )
    return dict(scores=cost, proof=proof, games=games)


if __name__ == "__main__":
    panels()
    costs = []
    for h in range(12):
        f = work / f"eval-{h}.json"
        if not f.exists():
            put(f, evaluate(h))
        costs.append(read(f))
        print(h, costs[-1], flush=True)
    if not (out / "exam-cpu.json").exists():
        put(out / "exam-cpu.json", costs)
