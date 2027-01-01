"""Exhaustive continuations on further sampled roots. No fitting."""

from check_facts import (
    count,
    game,
    sym,
    out,
    rules,
    predictions,
    reference,
    random,
)
from common_acq import table, save
from games import visit, replay
import gzip
import json
import numpy as np


def key(path):
    board, side = replay(8, path)
    x, y = [sum(1 << m for m in board if board[m] == s) for s in [1, -1]]
    return (x, y), board, side


def test():
    bank = [rules((out / f"review-{k}-chain.txt").read_text()) for k in range(3)]
    assert len({tuple(t[:3] for t in ts) for ts in bank}) == 1
    seq = bank[0]
    repeated = [seq[0]] + [(299 + i, *seq[1][1:]) for i in range(1, 8)]
    seen = set()
    for name in ["proofs-0", "proofs-1", "challenge-0", "challenge-1"]:
        for path, *_ in json.loads(
            gzip.decompress((out / (name + ".gz")).read_bytes())
        ):
            seen.add(sym(*key([-1 if x == 64 else x for x in bytes.fromhex(path)])[0]))
    result = []
    for seed, n, empty, edge in [
        (758451, 8192, 4, False),
        (758452, 8192, 4, True),
        (758453, 512, 6, False),
        (758454, 512, 6, True),
    ]:
        rng = random.Random(seed)
        totals = np.zeros(10, dtype=np.int64)
        lines = []
        for batch in range(n // 256):
            boards, truth, examples = [], [], []
            while len(boards) < 256:
                path = game(8, rng, edge)
                if not path:
                    continue
                for _ in range(empty - 4):
                    while path.pop() == -1:
                        pass
                pair, b, side = key(path)
                ident = sym(*pair)
                if ident in seen:
                    continue
                seen.add(ident)
                stats = [0] * 3
                witness = {}
                visit(8, b, side, set(range(64)) - b.keys(), [], stats, witness)
                assert len(b) == 64 - empty
                boards.append(pair)
                truth.append(sum(1 << i for i in b if i not in witness))
                examples.append((path, stats, witness))
                totals[:3] += stats
            target = np.array(truth, dtype=np.uint64)
            y = predictions(0, "chain", boards, "review")[-1]
            z = reference(boards, repeated)[-1]
            totals[3:] += [
                count(target).sum(),
                count(y & target).sum(),
                count(y & ~target).sum(),
                int((y & ~target != 0).sum()),
                count(z & target).sum(),
                count(z & ~target).sum(),
                int((z & ~target != 0).sum()),
            ]
            for i, (path, stats, witness) in enumerate(examples):
                failed = int((y[i] | z[i]) & ~target[i])
                lines.append(
                    [
                        bytes(64 if m < 0 else m for m in path).hex(),
                        stats,
                        truth[i],
                        int(y[i]),
                        int(z[i]),
                        {m: v for m, v in witness.items() if (failed >> m) & 1},
                    ]
                )
        save(
            f"stress-{seed}.gz",
            gzip.compress(
                json.dumps(lines, separators=(",", ":")).encode(),
                compresslevel=3,
                mtime=0,
            ),
        )
        result.append([seed, n, empty, int(edge), *totals.tolist()])
        print(result[-1], flush=True)
    table(
        "stress.csv",
        "seed games empty shift nodes passes leaves permanent correct refuted affected repeat_correct repeat_refuted repeat_affected",
        result,
    )


if __name__ == "__main__":
    test()
