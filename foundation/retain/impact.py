"""Post hoc policy substitution, fixed state, seed and simulation count."""

from ladder import binpath, lab, results, guided, load, write, ask
from learn_adapter import check_load
from world import replay

if __name__ == "__main__":
    rows = []
    for i, pair in enumerate(load(results / "charge.gz")):
        check_load()
        rec = load(lab / f"{i}-retain-base-5000.gz")
        for seat, game in enumerate(pair):
            path = bytes.fromhex(rec["pair"][seat][0])
            for ply, prev, fit, replayed, timed in game:
                b = replay("o", path[:ply])
                n = replayed[3]
                effects = {}
                for mode in ("base", "static", "renew"):
                    q = f"{guided.state(b)} {mode} {511234000 + i * 1000 + ply} {ply} {n} 0 2"
                    prior, other, move, count, _, chosen, *_ = map(
                        float, ask([str(binpath.with_name("charge"))], q).split()
                    )
                    assert count == n and {prior, other} == set(replayed[:2])
                    if prior == replayed[0]:
                        assert move == path[ply]
                    effects[mode] = [int(chosen), int(prior), int(move)]
                rows.append([i, seat, ply, fit, replayed[0], path[ply], effects])
    write(results / "impact.gz", rows)
    for mode in ("base", "static", "renew"):
        print(
            mode,
            len(rows),
            [sum(r[6][mode][k] != r[3 + k] for r in rows) for k in range(3)],
        )
