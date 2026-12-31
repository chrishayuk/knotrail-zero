"""Additional acquisition histories and held-out openings registered in FOLLOWUP.md."""

from arena_data import (
    w,
    exclude,
    roots,
    batch,
    load,
    write,
    digest,
    Random,
    out,
    tmp,
    sample,
)
from transfer import source, transfer
import sys

sys.path.insert(0, "foundation/invent")
from exam import play, certify, bank_for
from audit import population, check
from pathlib import Path
import sys, tempfile


def exclusions():
    seen = exclude("c") | roots("c", "c")
    for row in population("c"):
        k = w.key("c", w.replay("c", bytes.fromhex(row["root"])))
        assert k not in seen
        seen.add(k)
    return seen


def newdata(fit):
    seen = exclusions()
    for j in range(12):
        file = out / f"r{j}.gz"
        seed = 9172000 + j
        rng = Random(seed)
        if fit:
            private = seen.copy()
            write(
                file,
                dict(seed=seed, batches=[batch("c", rng, private) for _ in range(3)]),
            )
        for rows in load(file)["batches"]:
            for r in rows:
                k = w.key("c", w.replay("c", bytes.fromhex(r["path"])))
                assert k not in seen
                seen.add(k)
    return seen


def fit():
    newdata(True)
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        d = Path(d)
        fresh = transfer("c", d, source(d), "r", 12)
        frozen = [load(out / "frozen.json")["specs"]["c"][3]] + fresh[1::2]
        write(out / "replication.json", frozen)
        print(digest(frozen))


if __name__ == "__main__" and sys.argv[1] == "fit":
    fit()


def evaluate():
    seen = newdata(False)
    frozen = load(out / "replication.json")
    assert (
        digest(frozen)
        == "3e3e5ec14498711db96123e8015da9047bd3cd72f06bca444ade155d17c2f176"
    )
    for s in frozen:
        s["arms"] = {
            k: a
            for k, a in s["arms"].items()
            if k in ("before", "all", "apply") or k.startswith("fixed")
        }
    aliases, bank = bank_for(frozen)
    for s, a in zip(frozen, aliases):
        a["revert"] = a["A"] if s["arms"]["all"] else a["before"]
    rng = Random(917201)
    for block in range(12):
        rows = []
        for i in range(64 * block, 64 * (block + 1)):
            p, b = sample("c", rng, seen, 8 + 8 * (i % 2) if i < 512 else "end")
            results = [
                (
                    [play("c", s, a, p, b, False, seat) for seat in (0, 1)]
                    if i < 512
                    else certify("c", s, a, p, b, False)
                )
                for s, a in bank
            ]
            rows.append(dict(root=bytes(p).hex(), results=results))
        write(out / f"rep{block:02}.gz", rows)
        print(block, len(bank), digest(rows)[:8], flush=True)
    write(out / "rep-index.json", aliases)


def verify():
    terminal = []
    proof = []
    paths = set()
    for i in range(12):
        for rows in load(out / f"r{i}.gz")["batches"]:
            for r in rows:
                paths.add(r["path"])
                for p, z in r["lines"]:
                    terminal.append((r["path"] + p, z * (-1) ** (len(p) // 2)))
    count = len(terminal)
    for i in range(12):
        for r in load(out / f"rep{i:02}.gz"):
            paths.add(r["root"])
            for record in r["results"]:
                if i < 8:
                    for seat, (p, z) in enumerate(record):
                        terminal.append(
                            (r["root"] + p, z * (-1) ** (len(p) // 2 - seat))
                        )
                else:
                    proof.append((r["root"] + " " + record[0], record[1]))
    assert len(paths) == 3072
    check("c", count, terminal, proof, paths)


if __name__ == "__main__" and sys.argv[1] == "play":
    evaluate()
    verify()
