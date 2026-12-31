from exam import index, simulate
from game import *
from roots import excluded


def run():
    seen = excluded()
    for h in range(12):
        for roots in read(out / f"roots{h}.gz"):
            for p in roots:
                seen.add(sym(replay(bytes.fromhex(p))))
    for name in ["exam.json", "confirm.json"]:
        for group in read(out / name):
            for roots in group.values():
                for p in roots:
                    seen.add(sym(replay(bytes.fromhex(p))))
    aliases, bank, stages = index(
        [
            {k: v for k, v in x.items() if k in ("early", "noFirst", "first")}
            for x in read(out / "refits.gz")
        ]
    )
    save(out / "parent-index.json", aliases)
    for j in range(2):
        rng = Random(928410 + j)
        rows = [
            simulate(sample(rng, 58 - 2 * j, seen), bank, stages) for _ in range(256)
        ]
        save(out / f"parents{j}.gz", rows)
        print(j, sum(r["refs"]["A"][1] for r in rows), sum(r["ceil"][2] for r in rows))
        for h, a in enumerate(aliases):
            wins = {
                k: {i for i, r in enumerate(rows) if r["players"][id][1]}
                for k, id in a.items()
            }
            A = {i for i, r in enumerate(rows) if r["refs"]["A"][1]}
            bound = {i for i, r in enumerate(rows) if r["ceil"][2]}
            print(
                h + 6,
                len(wins["early"]),
                len(wins["early"] - bound),
                len(A - wins["early"]),
                len(wins["noFirst"] - bound),
                len(wins["early"] - bound - wins["first"] - wins["noFirst"]),
            )


if __name__ == "__main__":
    run()
