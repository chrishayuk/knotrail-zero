"""Replay the single-read interventions and check the full continuation."""

from logbook import out, load, save
from fetch import Address, programs
from games import replay
from rounds import state
from lazy import Reader
from trace_address import square
from convert import apply, choices
from collisions import margin
import json
import sys
import numpy as np


def position(panel, i):
    a, b, j, t = map(int, load(f"{panel}-ordinary.gz")[i].split())
    path = (out / f"{panel}.txt").read_text().splitlines()[j][: 2 * t]
    board, side = replay(8, [-1 if m == 64 else m for m in bytes.fromhex(path)])
    assert state(board, side) == (a, b)
    return path, {p: c * side for p, c in board.items()}


def main(panel):
    results = {}
    for name, event in json.loads(
        (out / f"{panel}-navigation.json").read_text()
    ).items():
        k, j = event["history"], event["slot"]
        path, b = position(panel, event["row"])
        _, other = position(panel, event["alternative_row"])
        rule = programs(k)[0][4, j]

        def cell(s):
            return ord(s[0]) - 65 + 8 * (int(s[1]) - 1)

        move = cell(event["move"])
        from trace_address import describe

        for pos, site in [(b, "observed"), (other, "training_mode")]:
            assert move in choices(pos, 1)
            assert describe(state(pos, 1), rule, move)[0][0] == event[site]
        reader = Reader(b)
        new = reader.get(int(rule[3]), cell(event["observed"]))
        old = reader.get(int(rule[3]), cell(event["training_mode"]))
        assert new != old
        ms = choices(b, 1)
        root = Address(k, [state(b, 1)])
        scores = root.predictions(k)[5]
        assert np.allclose(scores, event["original_scores"])
        swap = scores.copy()
        swap[ms.index(move)] += programs(k)[1][4, j] * (int(old) - int(new))
        assert np.allclose(swap, event["one_changed"])
        assert square(ms[scores.argmax()]) == event["choice"]
        assert square(ms[swap.argmax()]) == event["frozen_destination_choice"]
        # Independent exhaustive tree, with frozen 004 for every later own turn.
        queries = {}

        def tree(pos, s):
            legal = choices(pos, s)
            if not legal:
                if not choices(pos, -s):
                    return sum(pos.values())
                return tree(pos, -s)
            key = None
            if s == 1 and len(legal) > 1:
                key = state(pos, s)
                queries[key] = None
            return key, {a: tree(apply(pos, s, a), -s) for a in legal}

        games = {m: tree(apply(b, 1, m), -1) for m in ms}
        keys = list(queries)
        for start in range(0, len(keys), 1024):
            batch = keys[start : start + 1024]
            continuation = Address(k, batch)
            predicted = continuation.predictions(k)[5]
            for key, sl in zip(batch, continuation.slices(), strict=True):
                z = predicted[sl]
                queries[key] = continuation.moves[sl][z == z.max()].tolist()

        def worst(node):
            if isinstance(node, int):
                return node
            key, branches = node
            return min(worst(branches[m]) for m in (queries[key] if key else branches))

        exact = {square(m): margin(apply(b, 1, m), -1) for m in ms}
        assert {m: int(np.sign(v)) for m, v in exact.items()} == event["wdl"]
        results[name] = dict(
            **event,
            path=path,
            board=[
                "".join({0: ".", 1: "X", -1: "O"}[b.get(i, 0)] for i in range(y, y + 8))
                for y in range(0, 64, 8)
            ],
            probe_at_actual=bool(new),
            probe_at_mode=bool(old),
            perfect_margin=exact,
            policy_margin={square(m): worst(node) for m, node in games.items()},
        )
    save(f"{panel}-demonstration.json", json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
