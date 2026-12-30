"""Replicate the locked interventions on new positions."""

import json
from xii import out, read, put, cpu, record, inputs, pairs, generate, exclude, sha
from xi_fresh import prior
from report12 import summarize

folder = out / "replication"
folder.mkdir(exist_ok=True)


def run():
    lock = read(out / "lock.json")
    for f, d in lock["sha"].items():
        assert sha((out / f).read_bytes()) == d
    for g in ("o", "c"):
        seen = exclude(g)
        for i in range(3):
            seen.update(map(tuple, read(out / f"{g}-train{i}.gz")["visited"]))
        if g == "o":
            seen.update(prior())
        for kind in ["challenge", "roots", "games"]:
            seen.update(tuple(x[:2]) for x in read(out / f"{g}-{kind}.gz"))
        data = dict(names=lock["names"])
        t = cpu()
        for j, (kind, n) in enumerate([("roots", 8192), ("games", 2048)]):
            rows, _ = generate(g, kind, n, 160000000 + 100 * ord(g) + j, seen)
            put(folder / f"{g}-{kind}.gz", rows)
            raw = inputs(
                g,
                11,
                "play" if j else "proof",
                out / f"{g}-models21.txt",
                body=pairs(rows),
            )
            v = [json.loads(s) for s in raw]
            assert len(v) == n and all(len(x) == 22 - j for x in v)
            data[kind] = v
        put(folder / f"{g}-exam.gz", data)
        record(g + "-retest", cpu() - t)
        z = summarize(data)
        put(folder / f"{g}-summary.json", z)
        print(g, z["off"]["initial"])
        for k, v in list(z.items())[:9]:
            print(
                k,
                len(v["added"]),
                len(v["lost"]),
                v["score"],
                v["vs_half"],
                v["budgets"],
                flush=True,
            )


if __name__ == "__main__":
    run()
