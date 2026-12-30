"""Construct a replayable certificate using only legal moves and raw action scores."""

from lineage import trace
from fit import dest, put, read
from replay import board
from examine import batch, state
from panel import options, apply


def explore(h, index, arm, node, refit=False):
    _, bank = trace(h)
    keys = [arm, f"{arm}.{node}.release", f"{arm}.{node}.mute"]
    models = {k: bank[k] for k in keys}
    ref = read(dest / f"r/links-{h}.gz")
    if refit:
        from promote import route

        fit = read(dest / f"cuts/{h}-{arm}.gz")["hist"]
        models["off"] = fit[-1]["terms"]
        linked = [t[:] for t in models["off"]]
        original = bank[arm]
        from screen_parents import source

        parent = next(j for j, t in enumerate(source(h)) if t[0] == node)
        for stage in (1, 2, 3):
            seats = {(a, b) for a, b, g in route(h, arm, stage, fit[1]) if g == parent}
            for t in linked:
                if (t[0] - 1200) // 20 == stage and tuple(t[1:3]) in seats:
                    t[3:5] = [parent, original[parent][0]]
        models["attached"] = linked
        record = read(dest / f"cuts/{arm}/proof-{h}.gz")
        for tag in ("off", "attached"):
            j = record["names"].index(tag)
            ref[tag] = [z[2 * j : 2 * j + 2] for _, z in record["rows"]]
        keys = list(models)
    start, c = board(read(dest / "r/end.json.gz")[index])

    def child(b, s, m):
        t = list(b)
        apply(t, s, m)
        return "".join(t)

    def legal(b, s):
        return options(b, s) or ([64] if options(b, "BW"[s == "B"]) else [])

    other = "BW"[c == "B"]
    states = {}
    pending = {"".join(start)}
    while pending:
        query = [b for b in sorted(pending) if b not in states and options(b, c)]
        pending = set()
        if not query:
            break
        rows, _ = batch(h, models, "scores", [state(b, c) for b in query])
        for b, row in zip(query, rows, strict=True):
            scores = list(map(int, row.split()[1:]))
            ms = options(b, c)
            assert len(scores) == len(ms) * len(keys)
            states[b] = [ms, scores]
            for j in range(len(keys)):
                m = ms[max(range(len(ms)), key=lambda i: scores[len(keys) * i + j])]
                t = child(b, c, m)

                def responses(pos):
                    for a in legal(pos, other):
                        q = child(pos, other, a)
                        if legal(q, c) == [64]:
                            responses(q)
                        elif options(q, c):
                            pending.add(q)

                responses(t)
    return dict(
        h=h,
        root=index,
        node=node,
        arm=arm,
        start="".join(start),
        side=c,
        records=states,
        expected=[ref[k][index] for k in keys],
    )


def verify(case):
    c = case["side"]

    def lines(b, s, j, path):
        other = "BW"[s == "B"]
        moves = options(b, s)
        if not moves:
            if not options(b, other):
                d = b.count(c) - b.count("W" if c == "B" else "B")
                yield (d > 0) - (d < 0), path, b
                return
            yield from lines(b, other, j, path + [64])
            return
        if s == c:
            ms, values = case["records"][b]
            assert moves == ms
            moves = [
                ms[
                    max(
                        range(len(ms)),
                        key=lambda i: values[len(case["expected"]) * i + j],
                    )
                ]
            ]
        for m in moves:
            t = list(b)
            apply(t, s, m)
            yield from lines("".join(t), other, j, path + [m])

    for j in range(len(case["expected"])):
        leaves = list(lines(case["start"], c, j, []))
        for outcome, sequence, end in leaves:
            b = list(case["start"])
            for i, m in enumerate(sequence):
                apply(b, c if i % 2 == 0 else ("W" if c == "B" else "B"), m)
            assert "".join(b) == end and all(not options(b, s) for s in "BW")
            margin = (b.count("B") - b.count("W")) * (1 if c == "B" else -1)
            assert outcome == (margin > 0) - (margin < 0)
            assert (b.count("B") - b.count("W")) * (1 if c == "B" else -1) == b.count(
                c
            ) * 2 - 64 + b.count(".")
        v, path, final = min(leaves)
        print(len(leaves), final.count("B"), final.count("W"), end=" ")
        assert [path[0], v] == case["expected"][j], (
            case["root"],
            j,
            v,
            path,
            case["expected"],
        )
        print(
            case["root"],
            j,
            v,
            " ".join(
                "pass" if i == 64 else "ABCDEFGH"[i % 8] + str(i // 8 + 1) for i in path
            ),
        )


if __name__ == "__main__":
    cases = [explore(0, i, "random", 1366) for i in (22, 153, 307)] + [
        explore(9, 296, "future", 1370)
    ]
    for case in cases:
        verify(case)
    put(dest / "r/continuations.gz", cases)
    joint = explore(9, 296, "future", 1370, refit=True)
    verify(joint)
    put(dest / "cuts/joint.gz", joint)
