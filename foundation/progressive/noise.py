"""Replay a first estimate's ranking on an independent tape. Only use frozen policy outputs."""

from protocol import *
from statistics import mean


def best(v):
    return [j for j, x in enumerate(v) if x == max(v)]


def value(m):
    return 24 * sign(m) + m


def rescore(h, j, paths):
    d = read(R / f"teach-{h}-{j}.gz")["inherited"]
    spec = register(d["trials"]["512"]["spec"])
    rows = []
    for p, labels, second in zip(
        paths[512:640], d["lines"][512:640], d["second"], strict=True
    ):
        s = replay(p)
        random = [value(r[1][1]) for r in labels]
        both = [value(r[0][1]) + v for r, v in zip(labels, random, strict=True)]
        assert [int(p[:2], 16) for p, y in second] == list(moves(s))
        i = moves(s).index(score(s, spec))
        k = moves(s).index(base(s))

        def w(choices):
            return mean(50 + 50 * sign(second[a][1]) for a in choices)

        rows.append(
            dict(
                A=w([k]),
                fit=w([i]),
                random=w(best(random)),
                mixed=w(best(both)),
                any=w(range(len(labels))),
                ceiling=w(best([r[1] for r in second])),
            )
        )
    return {a: mean(r[a] for r in rows) for a in rows[0]}


if __name__ == "__main__":
    data = read(R / "training.gz")
    results = [
        [rescore(h, j, paths) for j, paths in enumerate(d["bands"])]
        for h, d in enumerate(data)
    ]
    save(R / "second.json", results)
    for s in [0, 3]:
        for j in range(4):
            print(
                s,
                j,
                {
                    k: round(mean(b[j][k] for b in results[s : s + 3]), 2)
                    for k in results[0][0]
                },
            )
