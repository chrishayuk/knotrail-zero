"""Intervene on just the late deductions, then test the actual frozen continuation."""

import itertools
import json
from base import out, store, util
from games import replay, capture
from portable import scores, marks, rules
from mine import layers, codebook
from assess import infer
from transfer import bit, members, coords
from functools import lru_cache


def analyse(e):
    k = e["k"]
    b, s = replay(8, [-1 if a == 64 else a for a in bytes.fromhex(e["prefix"])])
    b = {p: c * s for p, c in b.items()}
    ms = [p for p in range(64) if capture(b, 8, p, 1)]
    seq = infer(b, layers(b, codebook(util.programs[k]))["links"], rules)
    assert seq[-1] == marks(b, 8)[-1]

    def choice(mask):
        z = scores(k, 8, b, 1, ms, mask)
        return [a for a, v in zip(ms, z) if v == max(z)]

    target = choice(seq[-1])
    assert (
        coords(bit(target), 8) == e["full"]
        and coords(bit(choice(seq[1])), 8) == e["one"]
    )
    extra = list(members(seq[-1] ^ seq[1]))
    for size in range(1, len(extra) + 1):
        enough = [
            coords(bit(x), 8)
            for x in itertools.combinations(extra, size)
            if choice(seq[1] | bit(x)) == target
        ]
        if enough:
            break

    @lru_cache(None)
    def walk(us, them, side, passed):
        board = dict.fromkeys(members(us), 1) | dict.fromkeys(members(them), -1)
        moves = [p for p in range(64) if capture(board, 8, p, side)]
        if not moves:
            if passed:
                return int(us.bit_count() > them.bit_count()) - int(
                    us.bit_count() < them.bit_count()
                )
            return walk(us, them, -side, True)
        if side == 1 and len(moves) > 1:
            z = scores(k, 8, board, 1, moves, marks(board, 8)[-1])
            moves = [a for a, v in zip(moves, z) if v == max(z)]
        return min(after(board, a, side) for a in moves)

    def after(board, a, side):
        inv = capture(board, 8, a, side)
        assert inv
        position = board | dict.fromkeys(inv + [a], side)
        return walk(
            *(bit(p for p in position if position[p] == c) for c in [1, -1]),
            -side,
            False,
        )

    names = coords(bit(ms), 8)
    return dict(
        key=e["key"],
        rows=[
            "".join({1: "X", -1: "O", 0: "."}[b.get(y * 8 + x, 0)] for x in range(8))
            for y in range(8)
        ],
        minimal=enough,
        short=dict(zip(names, scores(k, 8, b, 1, ms, seq[1]))),
        full=dict(zip(names, scores(k, 8, b, 1, ms, seq[-1]))),
        forced_then_policy={name: after(b, a, 1) for name, a in zip(names, ms)},
        visited=walk.cache_info().currsize,
    )


examples = json.loads((out / "swings.json").read_text())
result = {key: analyse(e) for key, e in examples.items()}
store("trace.json", json.dumps(result, indent=1) + "\n")
print(result)


def refute(e):
    from late import values
    from games import visit

    b, s = replay(8, [-1 if a == 64 else a for a in bytes.fromhex(e["prefix"])])
    board = {p: c * s for p, c in b.items()}
    flipped = {}
    visit(8, board, 1, set(range(64)) - board.keys(), [], [0, 0, 0], flipped)
    assert not bit(flipped) & marks(board, 8)[-1]

    def walk(b, s, path):
        empty = set(range(64)) - b.keys()
        ms = sorted(p for p in empty if capture(b, 8, p, s))
        if not ms:
            if any(capture(b, 8, p, -s) for p in empty):
                return walk(b, -s, path + [dict(side=s, action="pass")])
            return sum(b.values()), path
        labels = values(8, b, s, empty)
        options = dict(zip(coords(bit(ms), 8), [labels[p] for p in ms]))
        if s == 1:
            z = scores(e["k"], 8, b, s, ms, marks(b, 8)[-1])
            ms = [a for a, v in zip(ms, z) if v == max(z)]
            assert len(ms) == 1
        return min(
            (
                walk(
                    b | dict.fromkeys([a, *capture(b, 8, a, s)], s),
                    -s,
                    path + [dict(side=s, action=coords(1 << a, 8)[0], wdl=options)],
                )
                for a in ms
            ),
            key=lambda r: r[0],
        )

    margin, line = walk(board, 1, [])
    assert margin < 0
    store(
        "refutation.json", json.dumps(dict(path=line, margin=margin), indent=1) + "\n"
    )


refute(examples["better"])
