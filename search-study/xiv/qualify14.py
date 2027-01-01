"""Two separate exams for each of 27 never-taught proposals."""

import json
from common14 import (
    read,
    put,
    out,
    Sampler,
    prior,
    canonical,
    run,
    pairs,
    training,
    cpu,
    receipt,
)
from learn13 import sha


def initial():
    lock = read(out / "lock.json")
    for f, v in lock["files"].items():
        assert sha((out / f).read_bytes()) == v
    seen = prior()
    for r in read(out / "screen.gz"):
        k = canonical("c", *r[:2])
        assert k not in seen
        seen.add(k)
    for s in training:
        for d in read(out / f"teach-{s}.gz").values():
            v = set(map(tuple, d["visits"]))
            assert not v & seen and {canonical("c", *r[:2]) for r in d["rows"]} <= v
            seen.update(v)
    return seen


def tasks():
    keys = sorted(
        k for k in read(out / "screen.json")["fixtures"] if "-train-" not in k
    )
    for i in (0, 1):
        for j, key in enumerate(keys):
            yield key, i, 183000000 + 1000 * i + 10 * j


def evaluate(key, kind, rows):
    raw = run(kind, key, out / "frozen.txt", body=pairs(rows))
    values = list(map(json.loads, raw.splitlines()))
    assert len(values) == len(rows)
    return values


def main():
    sampler = Sampler(initial())
    for key, i, seed in tasks():
        file = out / f"{key}-{i}.gz"
        if file.exists():
            more = [
                canonical("c", *r[:2]) for v in read(file).values() for r in v["rows"]
            ]
            assert not set(more) & sampler.seen and len(more) == len(set(more))
            sampler.seen.update(more)
            with sampler.block.open("a") as f:
                f.write(pairs(more))
            continue
        t = cpu()
        result = {}
        for j, (kind, n) in enumerate(
            [("challenge", 256), ("roots", 1024), ("games", 512)]
        ):
            rows, visits = sampler.sample(kind, key, n, seed + j)
            assert set(visits) == {canonical("c", *r[:2]) for r in rows}
            d = dict(rows=rows)
            if kind == "games":
                d["scores"] = evaluate(key, "play", rows)
                assert all(
                    len(r) == 18 and min(r) >= 0 and max(r) <= 4 and r[0] == 2
                    for r in d["scores"]
                )
            else:
                d["proof"] = evaluate(key, "proof", rows)
                if kind == "challenge":
                    d["trace"] = evaluate(key, "inspect", rows)
                    for (f, m, *_), r in zip(d["trace"], d["proof"], strict=True):
                        assert (
                            m[0] != m[1] and m == [x[0] for x in r[1:]] and len(f) == 38
                        )
                assert all(
                    len(r) == 19
                    and all(b <= r[0] and (not c or b == 1) for a, b, c in r[1:])
                    for r in d["proof"]
                )
            result[kind] = d
        put(file, result)
        receipt(f"{key}-{i}", t)


if __name__ == "__main__":
    main()
