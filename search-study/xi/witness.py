"""Reconstruct the changed decision and independently verify each score delta."""

from lattice import out, read, put, offer
from xi_learn import restrict
from branches import batch
from inputs import board, apply, options
from examine import state


def coordinate(i):
    return chr(65 + i % 8) + str(1 + i // 8) if i != 64 else "pass"


def count(b, m):
    y, x = divmod(m, 8)

    def inside(y, x):
        return min(y, x) >= 0 and max(y, x) < 8

    return 2 * sum(
        inside(y + i, x + j)
        and b[(y + i) * 8 + x + j] == "."
        and not inside(y + 2 * i, x + 2 * j)
        for i in (-1, 1)
        for j in (-1, 1)
    )


def main():
    d = out / "address"
    roots = read(d / "end.json.gz")
    cases = read(d / "paths.gz")["roots"]
    base, block, _, _ = offer(11, 7)
    assert block[0][1:] == [7, 24, -1, 0, -9488]
    models = dict(entry=base, single=restrict(base, block, 1))
    result = []
    for idx, t in cases.items():
        b, c = board(roots[int(idx)])
        before, after = t
        fork = next(i for i, (a, z) in enumerate(zip(before[1], after[1])) if a != z)
        if fork % 2:
            continue
        for m in before[1][:fork]:
            apply(b, c, m)
            c = "BW"[c == "B"]
        lines, _ = batch(11, models, "scores", [state(b, c)])
        raw = list(map(int, lines[0].split()[1:]))
        moves = options(b, c)
        assert len(raw) == 2 * len(moves)
        rows = []
        for m, x, y in zip(moves, raw[::2], raw[1::2], strict=True):
            n = count(b, m)
            assert y - x == -9488 * n
            rows.append([coordinate(m), n, x, y])
        for k, item in enumerate(t):
            assert rows[max(range(len(rows)), key=lambda j: rows[j][2 + k])][
                0
            ] == coordinate(item[1][fork])
        result.append(
            dict(
                index=int(idx),
                board="".join(b),
                side=c,
                values=rows,
                before=before[0],
                after=after[0],
                fork=fork,
                paths=[[coordinate(a) for a in v[1]] for v in t],
            )
        )
    put(d / "witness.json", sorted(result, key=lambda r: (r["fork"], r["index"])))
    print("directly visible forks", len(result))


if __name__ == "__main__":
    main()
