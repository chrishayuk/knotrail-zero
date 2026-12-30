"""Separate held-out samples. No exact outcomes are fed back into fitted models."""

from pathlib import Path
from evidence15 import (
    out,
    work,
    read,
    put,
    Sample,
    canonical,
    evaluate,
    sha,
    cpu,
    receipt,
    families,
)


def check():
    for f, h in read(out / "freeze.json").items():
        assert sha(Path(f).read_bytes()) == h
    for f, h in read(out / "teach-lock.json").items():
        assert sha((out / f).read_bytes()) == h


def reserve(s, keys):
    if s.g == "o":
        s.include([canonical("o", *r[:2]) for r in read(out / "screen.gz")])
    for k in keys:
        for i in (0, 1):
            s.include(read(out / f"teach-{i}-{k}.gz")["visits"])


def fresh(s, key, task, n, seed, file):
    if file.exists():
        rows = read(file)["rows"]
        assert len(rows) == n
        s.include([canonical(s.g, *r[:2]) for r in rows])
        return
    t = cpu()
    rows, _ = s.get(key, task, n, seed)
    d = dict(rows=rows)
    if task == "challenge":
        d["trace"] = evaluate(key, rows)
        d["proof"] = evaluate(key, rows, task="proof", cfg=work / "fixed")
        assert all(
            m[0] != m[1] and m[:2] == [r[1][0], r[2][0]]
            for (_, m, *_), r in zip(d["trace"], d["proof"], strict=True)
        )
    put(file, d)
    receipt(file.stem, t)


def main():
    check()
    offers = read(out / "offers.json")
    for g in "co":
        s = Sample(g)
        tags = ["add", "restore"] if g == "c" else ["othello"]
        reserve(s, [k for kind in tags for k in offers[kind]])
        for tag in tags:
            for i in (0, 1):
                for j, key in enumerate(offers[tag]):
                    seed = 193000000 + 10000 * families.index(tag) + i * 1000 + j * 10
                    fresh(s, key, "challenge", 192, seed, out / f"exam-{i}-{key}.gz")
                    if g == "c" and j % 3 == 0:
                        for q, (kind, n) in enumerate(
                            [("roots", 4096), ("games", 2048)]
                        ):
                            fresh(
                                s,
                                key,
                                kind,
                                n,
                                seed + q + 1,
                                out / f"{kind}-{i}-{key[:3]}-{tag}.gz",
                            )


if __name__ == "__main__":
    main()
