"""Post-freeze paired competitive evaluation. The original harness supplies legal replay and UCT."""

from evidence import archive, save, table, read as load, out
from queries import names, Player
from rounds import state, apply, searches, exclude
from unittest.mock import patch
from compare import check, interval, options, sym
from games import initial, replay
import numpy as np
import rounds
import gzip
import random
import sys


def openings():
    if (out / "starts.txt").exists() and "regen" not in sys.argv:
        return (out / "starts.txt").read_text().splitlines()
    known = exclude()
    for file in ["openings", "repeat"]:
        for path in (archive.prior.out / f"{file}.txt").read_text().splitlines():
            known.add(sym(*state(replay(8, bytes.fromhex(path))[0], 1)))
    for path in (archive.here / "excluded.txt").read_text().splitlines():
        known.add(sym(*state(replay(8, bytes.fromhex(path))[0], 1)))
    for path in (archive.out / "starts.txt").read_text().splitlines():
        known.add(sym(*state(replay(8, bytes.fromhex(path))[0], 1)))
    starts = []
    for family in range(2):
        rng = random.Random(682401 + family)
        boards = {i: (initial(8), []) for i in range(136)}
        for t in range(24 if family else 16):
            side = (-1) ** t
            req = {
                i: (*state(b, side), 682600 + i, t, 30)
                for i, (b, path) in boards.items()
                if options(b, side)
            }
            answers = searches(list(req.values())) if family and t >= 6 else {}
            boards = {i: boards[i] for i in req}
            for i, (b, path) in boards.items():
                m = answers[req[i]] if answers else rng.choice(options(b, side))
                apply(b, side, m)
                path.append(m)
        for b, path in boards.values():
            key = sym(*state(b, 1))
            if key not in known and options(b, 1):
                known.add(key)
                starts.append(bytes(path).hex())
                if len(starts) == 80 * (family + 1):
                    break
        assert len(starts) == 80 * (family + 1)
    save("starts.txt", "".join(p + "\n" for p in starts))
    return starts


def play(k, roots):
    with patch.object(rounds, "Batch", Player):
        return rounds.panel(k, roots, range(len(names)))


def main():
    starts = openings()
    scores = np.full((3, len(names), 160, 2), -1.0)
    for h in range(4):
        for k in range(3):
            name = f"games-{h}-{k}.gz"
            batch = {12000 + j: starts[j] for j in range(h * 40, h * 40 + 40)}
            if not (out / name).exists():
                assert "run" in sys.argv
                save(name, gzip.compress(play(k, batch), mtime=0))
            sample = []
            for r in load(name):
                *ids, path = r.split()
                i, a, s, z = map(int, ids)
                idx = (k, a, i - 12000, s)
                assert (
                    path.startswith(batch[i])
                    and scores[idx] < 0
                    and check(path, s, None) == z
                )
                scores[idx] = z / 2
                if i == min(batch):
                    sample.append(r)
            if "audit" in sys.argv:
                assert sorted(sample) == sorted(
                    play(k, {min(batch): batch[min(batch)]}).decode().splitlines()
                )
            print(h, k, flush=True)
    assert scores.min() >= 0
    rows = []
    for fam, span in [
        ("all", slice(None)),
        ("uniform", slice(80)),
        ("uct", slice(80, None)),
    ]:
        panel = scores[:, :, span].mean(3)
        for a, b in [
            *((i, 0) for i in range(len(names))),
            (4, 2),
            (4, 9),
            (4, 10),
            (7, 8),
            (7, 4),
            (5, 4),
            (6, 5),
            (4, 1),
        ]:
            x = panel[:, a]
            delta = x - panel[:, b]
            rows.append(
                [
                    fam,
                    names[a],
                    names[b],
                    *x.mean(1),
                    *interval(x.mean(0).tolist()),
                    *interval(delta.mean(0).tolist()),
                ]
            )
    table(
        "scores.csv",
        "family readout baseline h0 h1 h2 score lo hi delta lower upper",
        rows,
    )


if __name__ == "__main__":
    main()
