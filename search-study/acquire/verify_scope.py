"""Check whether any of the 6-empty revisions fired on actual Direct positions."""

from whole import out, variants, replay, bytes_to_path, state, arms, decide, read
from common_acq import table
from holdout import matrix
from program import evaluate, pick
from rounds import options
import gzip
import numpy as np
import json


def check(k):
    for name in ("promote", "flat"):
        assert read(k, "early", name) == read(k, "six", "first")
    games = {}
    for j in range(4):
        for line in gzip.open(out / f"cup-{j}-{k}.gz", "rt"):
            i, _, arm, opp, seat, _, path = line.split()
            games.setdefault((i, opp, int(seat)), {})[arm] = path
    assert len(games) == 256
    assert all(
        set(paths) == set(arms) and len(set(paths.values())) == 1
        for paths in games.values()
    )
    for opponent in ("uct", "edax"):
        x = []
        moves = []
        for (_, o, s), paths in games.items():
            if opponent != o:
                continue
            p = bytes_to_path(bytes.fromhex(paths["direct"]))
            placed = 0
            for t, m in enumerate(p):
                if m < 0:
                    continue
                if placed == 54 and t % 2 == s:
                    b, side = replay(8, p[:t])
                    if len(options(b, side)) >= 2:
                        x.append(state(b, side))
                        moves.append(m)
                placed += 1
        batch = matrix(x, k)
        observed = decide(k, x)
        assert all(np.array_equal(m, moves) for m in observed.values())
        for arm in set(arms) - set(variants) - {"first", "direct"}:
            bank = json.loads((out / f"0-{k}-six-{arm}.json").read_text())["bank"]
            scores = evaluate(batch, bank[-1])
            assert np.array_equal(batch["m"][pick(batch["r"], scores)], moves)
            change = scores - evaluate(batch, bank[0])
            starts = np.r_[0, 1 + np.flatnonzero(np.diff(batch["r"]))]
            active = (
                np.maximum.reduceat(change, starts)
                - np.minimum.reduceat(change, starts)
            ) > 1e-9
            yield [k, opponent, arm, len(moves), int(active.sum()), 0]


if __name__ == "__main__":
    table(
        "match-scope.csv",
        "fit opponent arm nonforced adjusted_ranking_margins changed_leaders",
        sorted(r for k in range(3) for r in check(k)),
    )
