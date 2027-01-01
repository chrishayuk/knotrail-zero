"""Independent panels, only after proposal, decision, and private tournament locks."""

from reconstruct import check, rank, roster, restore, fork_names
from branches import arena
from inputs import out, lab, put, read, identity, samples, cpu
from examine import prove, play


def panels():
    seen = check()
    frozen = read(out / "rank-lock.json")
    assert len(frozen) == 12
    for h, digest in enumerate(frozen):
        r = read(out / f"rank-{h}.gz")
        assert identity(r) == digest and rank(h, r["games"]) == r["ranks"]
        assert samples(False, 32, 109000000 + h, seen) == r["rows"]
    put(out / "end.json.gz", samples(True, 512, 105000000, seen))
    for h in range(12):
        put(out / f"direct-{h}.gz", samples(False, 128, 106000000 + h, seen))
        put(out / f"o-{h}.gz", samples(False, 32, 107000000 + h, seen))
    print("assessment locked", len(seen), flush=True)


def assess(h):
    models = restore(h)
    assert identity(models) == read(out / f"rank-{h}.gz")["digest"]
    entry = roster(models)
    entry.update({m: models[m] for m in fork_names})
    t = cpu()
    a = arena(h, entry, read(out / f"direct-{h}.gz"))
    put(out / f"duels-{h}.gz", a)
    direct = cpu() - t
    proof = prove(h, models, out)
    against = play(
        h, entry, out, read(out / f"o-{h}.gz"), list(entry), 108000000 + 64 * h
    )
    return dict(direct=direct, solver=proof, uct=against)


if __name__ == "__main__":
    panels()
    costs = []
    for h in range(12):
        f = lab / f"exam-{h}.json"
        if not f.exists():
            put(f, assess(h))
        costs.append(dict(rank=read(lab / f"rank-{h}.json"), **read(f)))
        print(h, flush=True)
    if not (out / "exam.json").exists():
        put(out / "exam.json", costs)
