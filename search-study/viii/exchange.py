"""Reciprocal controls never influence the evidence collected by the active pair."""

from forks import dest, read, source, put, lab, sha
from develop import lesson, collect, home, cpu

out = dest / "exchange"
out.mkdir(exist_ok=True)


def run(h):
    fork = read(dest / f"fork-{h}.gz")
    cut = fork["branches"][str(fork["parents"][0])][-1][1]["terms"]
    original = source(h)["hist"][-1]["terms"]
    items = dict(on=original, fixed=cut, own=cut, reverse=original)
    checks = (home / f"{36 + h}-check.txt").read_bytes().splitlines()
    rounds = []
    costs = []
    for j in range(10):
        t = cpu()
        trajectories = collect(h, 20 + j, items)
        cost = dict(teacher=cpu() - t)
        check = checks[j::10][:72]
        fits = {}
        for m, terms in items.items():
            stream = [g[1 if m in ("on", "fixed") else 2] for g in trajectories]
            fits[m], cost[m] = lesson(h, 20 + j, terms, stream, check)
        for m in items:
            items[m] = fits[m]["after"]["terms"]
        for a, b in [("on", "fixed"), ("own", "reverse")]:
            assert fits[a]["observations"] == fits[b]["observations"]
        rounds.append(dict(traces=trajectories, fits=fits))
        cost["total"] = cpu() - t
        costs.append(cost)
        put(lab / f"round-{h}-{j}.gz", dict(data=rounds[-1]))
    put(out / f"course-{h}.gz", rounds)
    put(lab / f"exchange-{h}.json", costs)
    print(h, "complete", flush=True)


if __name__ == "__main__":
    for h in range(12):
        if not (lab / f"exchange-{h}.json").exists():
            run(h)
    put(
        out / "lock.json",
        {f.name: sha(f.read_bytes()) for f in sorted(out.glob("course-*.gz"))},
    )
    if not (out / "cpu.gz").exists():
        put(out / "cpu.gz", [read(lab / f"exchange-{h}.json") for h in range(12)])
