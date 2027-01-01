from assess import *


def count():
    roots = prior("roots")
    moves = [a for a, *_ in prior("fresh0")]
    values = load("baseline")
    z = load("bounds")
    d = [Counter() for _ in range(4)]
    miss = 0
    for i, (p, a, y, row) in enumerate(zip(roots, moves, values, z, strict=True)):
        top = max(x for x in y if x != None)
        miss += y[a] != top
        for k, c in enumerate(d):
            u, v = row[k * 2 : k * 2 + 2]
            if u >= 0:
                assert y[u] == 1
            if v >= 0:
                assert y[a] == -1
            positive = u >= 0 and y[a] != 1
            negative = v >= 0 and top != -1
            c["construct"] += positive
            c["refute"] += negative
            c["both"] += positive and negative
            c["total"] += positive or negative
            c["unavoidable"] += v >= 0 and top == -1
    return dict(errors=miss, counts=d)


if __name__ == "__main__":
    import sys

    if "--record" in sys.argv:
        rows = []
        for p, line in zip(
            prior("roots"), Path("work/quiet/out").read_text().splitlines(), strict=True
        ):
            q, *a = line.split()
            assert p == q and len(a) == 8
            rows.append(list(map(int, a)))
        save("bounds", rows)
    print(count())
