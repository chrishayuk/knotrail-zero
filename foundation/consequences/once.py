"""Change only eligibility after a shared first intervention."""

from matches import (
    play,
    check_load,
    load,
    dest,
    digest,
    exclusion,
    mark,
    fresh,
    Random,
    write,
)

from direct_fit import acquire
import sys


def run(replica):
    seen = exclusion()
    for rows in load(dest / "solo-lessons.gz").values():
        for r in rows:
            mark(seen, bytes.fromhex(r["id"]), True)
    for j in range(2):
        for p in load(dest / f"matches{j}.gz")["roots"]:
            mark(seen, p, True)
    name = "solo"
    label = "once"
    if replica:
        for j in range(2):
            for p in load(dest / f"once{j}.gz")["roots"]:
                mark(seen, p, True)
        name = "replica"
        label = "validation"
        acquire(seen, 6, name)
    fits = load(dest / f"{name}.gz")
    assert len(fits) == 6 and load(dest / f"{name}-seal.json") == {
        k: digest(v) for k, v in fits.items()
    }
    for j in range(2):
        rng = Random(352801 + 10 * replica + j)
        panel = [fresh(rng, seen, 8 + 8 * (i % 2)) for i in range(64)]
        offers = {}
        games = {}
        for h, f in fits.items():
            check_load()
            games[h] = []
            for p, b in panel:
                pair = []
                for s in (0, 1):
                    repeated = play(p, b, s, f["model"], 0, offers)
                    once = play(p, b, s, f["model"], 0, offers, True)
                    assert once[2] == min(1, repeated[2])
                    if repeated[2] <= 1:
                        assert once == repeated
                    pair.append([once, repeated])
                games[h].append(pair)
            print("mismatch panel", j, h)
        write(
            dest / f"{label}{j}.gz",
            dict(roots=[p for p, b in panel], games=games, offers=offers),
        )


if __name__ == "__main__":
    run("--replica" in sys.argv)
