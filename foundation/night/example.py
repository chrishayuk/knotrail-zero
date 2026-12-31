"""A complete legal losing line and a winning response on the same Othello root."""

from qualification import digest, lab, load, write
from world import new, moves, outcome, advance


def example(panel="o0", i=36):
    paths = load(lab / f"{panel}-panel.json")["ends"]
    path = paths[i]
    row = load(lab / f"{panel}-diagnosis.gz")["rows"][i]
    assert row["a"] is False and row["b"] and row["strict"] and row["features"] is None
    b = new("o")
    for a in path:
        assert a in moves("o", b)
        b = advance("o", b, a)

    def follow(model):
        file = lab / ("o-" + digest([model, paths]) + ".proof.gz")
        flag, hexes = load(file)[i]
        actions = iter(bytes.fromhex(hexes))
        leaves = []

        def visit(board, t):
            legal = moves("o", board)
            if not legal:
                value = outcome("o", board) * (-1) ** len(t)
                leaves.append([list(t), value])
                return value > 0
            if len(t) % 2:
                return all(visit(advance("o", board, a), t + (a,)) for a in legal)
            a = next(actions)
            assert a in legal
            return visit(advance("o", board, a), t + (a,))

        assert visit(b, ()) == bool(flag) and next(actions, None) is None
        return leaves

    bad = follow(dict(game="Othello", entries=[]))
    good = follow(None)
    assert bad[-1][1] <= 0 and all(v == 1 for _, v in good)
    left = bad[-1][0]

    def shared(line):
        return next(
            (j for j, (a, c) in enumerate(zip(left, line)) if a != c),
            min(len(left), len(line)),
        )

    right = max((t for t, _ in good), key=shared)
    split = shared(right)
    assert split >= 2 and split % 2 == 0

    def states(t):
        board = b
        arr = []
        for j, a in enumerate(t + [None]):
            arr.append(
                dict(
                    board=(
                        board
                        if j % 2 == 0
                        else board.translate(str.maketrans("BW", "WB"))
                    ),
                    next=a,
                )
            )
            if a is not None:
                assert a in moves("o", board)
                board = advance("o", board, a)
        assert not moves("o", board)
        return arr

    return dict(
        panel=panel,
        index=i,
        path=path,
        split=split,
        left=states(left),
        right=states(right),
        winning_leaves=good,
        incumbent_prefix=bad,
        probes=row["probes"],
    )


if __name__ == "__main__":
    data = example()
    write(lab / "example.json", data)
    print(
        data["incumbent_prefix"][-1],
        len(data["winning_leaves"]),
        data["split"],
        [z["next"] for z in data["right"]],
    )
    for role in ("left", "right"):
        b = data[role][-1]["board"]
        print(role, b.count("B"), b.count("W"))
