"""Rebuild every contested primary win on an independent array board.

Use only compiled move scores from the learner. Never call native force or solve.
"""

from curriculum import out, read, put, options, apply, batch, state
from replay import board


def verify(h, roots):
    names = ("uniform", "learned")
    items = {m: read(out / f"{m}-{h}.gz")[-1]["fit"]["after"]["terms"] for m in names}
    p = read(out / f"proof-{h}.gz")
    idx = [2 * p["names"].index(m + "10") for m in names]
    query = {
        i: [z[j : j + 2] for j in idx]
        for i, (_, z) in enumerate(p["rows"])
        if (z[idx[0] + 1] == 1) != (z[idx[1] + 1] == 1)
    }
    todo = []
    for i in query:
        b, c = board(roots[i])
        for k in (0, 1):
            todo.append((i, k, b, c, True, []))
    worst = {(i, k): [2, []] for i in query for k in (0, 1)}
    leaves = 0
    while todo:
        active = {}
        jobs = []
        for i, k, b, c, turn, path in todo:
            moves = options(b, c)
            opp = "W" if c == "B" else "B"
            if not moves and not options(b, opp):
                n = (b.count(c) - b.count(opp)) * (1 if turn else -1)
                worst[i, k] = min(worst[i, k], [int(n > 0) - int(n < 0), path])
                leaves += 1
                continue
            if turn and len(moves) > 1:
                active[state(b, c)] = moves
            jobs.append((i, k, b, c, turn, path, moves or [64], opp))
        choices = {}
        if active:
            lines, _ = batch(h, items, "scores", list(active))
            for (s, ms), line in zip(active.items(), lines, strict=True):
                values = list(map(int, line.split()[1:]))
                assert len(values) == 2 * len(ms)
                choices[s] = [
                    ms[max(range(len(ms)), key=lambda j: values[2 * j + k])]
                    for k in (0, 1)
                ]
        todo = []
        for i, k, b, c, turn, path, moves, opp in jobs:
            if turn and len(moves) > 1:
                moves = [choices[state(b, c)][k]]
            if not path:
                assert moves == [query[i][k][0]]
            for m in moves:
                nb = list(b)
                apply(nb, c, m)
                todo.append((i, k, nb, opp, not turn, path + [m]))
    assert all(worst[i, k][0] == q[k][1] for i, q in query.items() for k in (0, 1))
    return dict(
        leaves=leaves, roots={str(i): [worst[i, k] for k in (0, 1)] for i in query}
    )


if __name__ == "__main__":
    roots = read(out / "end.json.gz")
    rows = [verify(h, roots) for h in range(12)]
    put(out / "defences.gz", rows)
    print(sum(len(r["roots"]) for r in rows), sum(r["leaves"] for r in rows))
