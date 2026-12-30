"""Keep the fork task and examination identical at every lesson count."""

from prefix import baseline, lab, folder
from economy import result, home
from data import put, sha, read, key
from examine import samples, prove, play
from confirm import validate
from outcomes import payoff
from measure import interval, check
from ledger import emit, cpu
from statistics import mean
import sys


def evaluate():
    locked = read(folder / "freeze.json")
    assert len(locked) == 6
    for name, d in locked.items():
        assert sha((folder / name).read_bytes()) == d
    used = {
        tuple(map(int, s.split())) for s in (home / "avoid").read_text().splitlines()
    }
    for k in range(48):
        for _, a, b in read(result / f"o-{k}.gz"):
            used.add(key(a, b))
    put(folder / "end.json.gz", samples(True, 1024, 65002001, used))
    for h in range(6):
        f = lab / f"panel-{h}.json"
        starts = samples(False, 128, 65001001 + h, used)
        put(folder / f"o-{h}.gz", starts)
        if f.exists():
            continue
        fits = read(folder / f"lineage-{h}.gz")
        players = {
            m: r["states"][2]["terms"]
            for m, r in fits.items()
            if m.startswith("fork") or m == "ordinary"
        }
        players["S"] = baseline(60 + h, "S")[2]["terms"]
        z = prove(h, players, folder)
        v = play(h, players, folder, starts, list(players), 65010001 + h * 256)
        put(f, dict(games=v, proof=z))
        print(h, v, flush=True)
    if not (folder / "assessment-costs.json").exists():
        put(
            folder / "assessment-costs.json",
            [read(lab / f"panel-{h}.json") for h in range(6)],
        )
    validate(folder, 6)


def analyse():
    d = read(folder / "margins.json.gz")
    costs = read(folder / "costs.json.gz")
    rows = []
    for h in range(6):
        fits = read(folder / f"lineage-{h}.gz")
        proofs = check(h, folder="prefix/")
        for i in range(11):
            m = "fork" + str(i)
            acc, force, _ = proofs[m]
            won = {j for j, q in enumerate(force) if q}
            if not i:
                prev = old = ever = won
            source = sum(cpu(costs[h][f"lesson{j + 1}"]) for j in range(i))
            fork = cpu(costs[h][m])
            rows.append(
                dict(
                    lineage=h,
                    lessons=i,
                    priorities=len(fits[m]["addresses"]),
                    weights=len(fits[m]["states"][-1]["terms"]),
                    earlier_cpu=source,
                    fork_cpu=fork,
                    accuracy=mean(acc),
                    current=len(won),
                    held=len(won & old),
                    lost=len(prev - won),
                    first=len(won - ever),
                    recovered=len((won - prev) & ever),
                    uct=mean(payoff(d[str(h)][m])),
                )
            )
            prev = won
            ever = ever | won
    emit(folder / "trajectory.csv", rows)
    names = [f"fork{i}" for i in range(11)] + ["ordinary", "S"]
    scores = {m: [mean(payoff(d[str(h)][m])) for h in range(6)] for m in names}
    comp = {
        m: interval([a - b for a, b in zip(scores["fork10"], v)], 100)
        for m, v in scores.items()
    }
    put(folder / "contrasts.json", dict(ten_minus=comp, uct=scores))
    print("scores", [(m, round(mean(v) * 100, 2)) for m, v in scores.items()])
    print("10 minus", {m: comp[m] for m in ["fork0", "fork1", "ordinary", "S"]})


if __name__ == "__main__":
    if "exam" in sys.argv:
        evaluate()
    analyse()
