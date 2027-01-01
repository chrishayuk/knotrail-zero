"""Classify the signed effect of changing the prefix under each frozen finish."""

from analyse import *
from collections import Counter


def direction(x):
    return (x > 0) - (x < 0)


def table(k, arm):
    aliases = get(k + ".json")
    counts = Counter()
    examples = {}
    for idx, r in enumerate(rows(k)):
        for seat, s in enumerate(r["seats"]):
            for h, a in enumerate(aliases):

                def get_game(code):
                    return s["games"][a[code]], s["handoff"][str(a[code])]

                (b, b0), (c, c0) = get_game("rc"), get_game(arm)
                x = c0[1] - b0[1]
                y = c[1] - b[1]
                tag = f"{direction(x)},{direction(y)}"
                counts[tag] += 1
                if x * y < 0:
                    i = next(
                        j
                        for j, (u, v) in enumerate(
                            zip(bytes.fromhex(b[0]), bytes.fromhex(c[0]))
                        )
                        if u != v
                    )
                    stem = r["root"] + b[0][: 2 * i]
                    remaining = 60 - sum(m != 64 for m in bytes.fromhex(stem))
                    assert i % 2 == seat and 17 <= remaining <= 32
                    examples.setdefault(
                        tag,
                        dict(
                            panel=k,
                            opening=idx,
                            history=h,
                            seat=seat,
                            empty=remaining,
                            common=stem,
                            old=b,
                            new=c,
                            oldWithA=b0,
                            newWithA=c0,
                        ),
                    )
    return dict(matrix=dict(counts), examples=examples)


if __name__ == "__main__":
    for k in ["one", "two"]:
        q = {a: table(k, a) for a in ["learned", "512", "context", "solo0"]}
        put(k + "-contrast.json", q)
        print(k, q["learned"]["matrix"], q["512"]["matrix"])
