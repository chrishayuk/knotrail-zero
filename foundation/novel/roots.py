"""Export identities only. No label, winning set or witness is supplied to acquisition."""

from game import *

repair = Path("foundation/repair/results")
invent = Path("foundation/invent/results")


def excluded():
    keys = set()

    def block(p):
        keys.add(sym(replay(p)))

    for j in range(3):
        for p in read(repair / f"panel{j}.gz")["paths"]:
            block(p)
    for rows in read(repair / "lessons.gz"):
        for row in rows:
            block(bytes.fromhex(row["id"]))
    for name in ["source", "o"]:
        for i in range(6):
            for group in read(invent / f"{name}{i}.gz")["batches"]:
                for row in group:
                    block(bytes.fromhex(row["path"]))
    for i in range(12):
        for row in read(invent / f"o-play{i:02}.gz"):
            block(bytes.fromhex(row["root"]))
    for i in range(3):
        for group in read(Path("foundation/two/results") / f"o{i}.gz").values():
            for r in group["rows"]:
                block(bytes.fromhex(r["id"]))
    for group in read(Path("foundation/two/results/o-boards.json")).values():
        for p in group:
            block(p)
    return keys


if __name__ == "__main__":
    seen = excluded()
    print("excluded", len(seen), flush=True)
    for h in range(6):
        rng = Random(928100 + h)
        data = [
            [sample(rng, 60 - e, seen, True) for _ in range(1056)] for e in (2, 4, 6)
        ]
        save(out / f"roots{h}.gz", data)
        print(h, len(seen), digest(data)[:10], flush=True)
