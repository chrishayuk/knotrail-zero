"""Cross-check implementations, action sets, interventions and seed separation."""

import gzip
import csv
import json
import random
import numpy as np
from base import out, lab, util
from match import openings
from portable import parity, scores, marks
from games import replay
from late import values
from compare import sym
from transfer import bit
from fit import data, marked, vocab
from verify import policy, score
import subprocess


def audit():
    parity()
    x = openings()
    y = openings(True)
    assert len(set(x.values()) | set(y.values())) == 320
    assert (out / "starts.txt").read_text() == "".join(
        f"{j} {p}\n" for j, p in x.items()
    )
    keys = set()
    for p in [*x.values(), *y.values()]:
        b, _ = replay(8, bytes.fromhex(p))
        keys.add(sym(*(bit(i for i in b if b[i] == s) for s in (1, -1))))
    assert len(keys) == 320
    for k in range(3):
        f = json.loads((out / f"fit-{k}.json").read_text())
        with (out / "fits.csv").open() as fp:
            metric = {
                r["model"]: float(r["validation"])
                for r in csv.DictReader(fp)
                if int(r["k"]) == k and r["model"] != "plain"
            }
        assert f["selected"] == min(metric, key=metric.get)
        active = f["models"][f["selected"]]
        assert any(max(r[3], r[5]) >= 4 for r in active)
        assert not any(max(r[3], r[5]) >= 4 for r in f["models"]["plain"])
        assert len(vocab) == 1056 and sum(~marked) == 480
        assert len(active) <= 48
        for prefix in ("policy", "control"):
            exported = [
                list(map(float, line.split()[1:]))
                for line in (out / f"{prefix}-{k}.txt").read_text().splitlines()
                if line.startswith("1 ")
            ]
            assert exported == active
        # Confirm the final binary still replays every original match bit for bit.
        assert subprocess.check_output(
            [lab / "port/play", "play", str(k)], input=(out / "starts.txt").read_bytes()
        ) == gzip.decompress((out / f"games-{k}.gz").read_bytes())
        parent = policy(util.iv / f"results/{671104 + k}/4-1.policy")
        X, g, t, z, games, occ = data(k)
        assert set(games) == set(range(128))
        assert np.allclose(np.bincount(g, weights=t), 1.0)
        pos = 0
        for line in gzip.decompress((out / f"train-{k}.gz").read_bytes()).splitlines():
            _, _, a, b, *mv = map(int, line.split())
            if len(mv) < 4:
                continue
            ms = mv[::2]
            if pos % 151 == 0:
                board = {
                    i: 1 if (a >> i) & 1 else -1
                    for i in range(64)
                    if ((a | b) >> i) & 1
                }
                mask = marks(board, 8)[-1]
                ids = g == pos
                assert np.allclose(z[ids], [score(parent, board, p) for p in ms])
                for plain, terms in [(False, active), (True, f["models"]["plain"])]:
                    expected = z[ids].copy()
                    n = len(board)
                    for gate, w, i, c, j, d in terms:
                        if [True, n <= 32, n > 32, n <= 48, n > 48][gate]:
                            expected += (
                                X[ids, vocab.index((i, c, j, d))].astype(float) * w
                            )
                    assert np.array_equal(
                        expected,
                        scores(k, 8, board, 1, ms, 0 if plain else mask, plain),
                    )
            pos += 1
        assert pos == g[-1] + 1
        print("history", k, pos, "training boards verified", flush=True)
        del X
    # Search labels only appear in these diagnostic checks.
    rng = random.Random(676999)
    for n in [8, 10, 12, 16, 20]:
        evidence = json.loads(gzip.decompress((out / f"exact-{n}.gz").read_bytes()))
        for path, v in rng.sample(evidence, 20):
            b, s = replay(n, path)
            assert {int(i): z for i, z in v.items()} == values(
                n, b, s, set(range(n * n)) - b.keys()
            )
    print("audit passed")


if __name__ == "__main__":
    audit()
