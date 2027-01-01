"""Disjoint qualification for transplanted offers and timing controls."""

from timing import folder, models
from splice import prior, dst, policies, menu, append, choose
from reconstruct import restore
from branches import arena, finish
from inputs import out, lab, read, put, identity, sha, samples, key, cpu
from examine import prove

exam = out / "followup"
exam.mkdir(exist_ok=True)


def panels():
    for d in [dst, folder]:
        lock = read(d / "lock.json")
        assert len(lock) == 12
        assert all(sha((d / name).read_bytes()) == v for name, v in lock.items())
    seen = prior()
    for h in range(12):
        for r in read(dst / f"splice-{h}.gz"):
            for _, a, b in r["roots"]:
                k = key(a, b)
                assert k not in seen
                seen.add(k)
    put(exam / "end.json.gz", samples(True, 512, 114000000, seen))
    for h in range(12):
        put(exam / f"duel-{h}.gz", samples(False, 128, 113000000 + h, seen))


def recover(h):
    orig = read(out / f"study-{h}.gz")
    all_models = restore(h)
    items = {"entry": all_models["entry"], "defer": all_models["defer10"]}
    active = {m: items["entry"] for m in policies}
    for j, r in enumerate(read(dst / f"splice-{h}.gz")):
        g = r["games"]
        assert finish(g["names"], r["roots"], g["rows"]) == g["scores"]
        offers = menu(orig["rounds"][j])
        assert r["offers"] == offers
        for m in policies:
            a = r["actions"][m]
            assert choose(m, offers, 100 * h + j, g["scores"]) == {
                k: v for k, v in a.items() if k not in ("graph", "after")
            }
            if a["take"]:
                active[m] = append(active[m], offers[a["take"]]["block"])
            assert identity(active[m]) == a["after"]
            items[m + str(j + 1)] = active[m]
    items.update(models(h, read(folder / f"path-{h}.gz")))
    return items


if __name__ == "__main__":
    panels()
    costs = []
    for h in range(12):
        f = lab / f"next-{h}.json"
        if not f.exists():
            t = cpu()
            items = recover(h)
            roster = {
                k: v
                for k, v in items.items()
                if k in ("entry", "defer", "restricted10", "pooled10")
                or k.startswith("time")
            }
            g = arena(h, roster, read(exam / f"duel-{h}.gz"))
            put(exam / f"games-{h}.gz", g)
            put(f, dict(play=cpu() - t, solver=prove(h, items, exam)))
        costs.append(read(f))
        print(h, flush=True)
    if not (exam / "cpu.json").exists():
        put(exam / "cpu.json", costs)
