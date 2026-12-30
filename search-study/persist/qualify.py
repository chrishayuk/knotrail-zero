"""Replay frozen policies in a separate port with only match settings changed."""

import subprocess
import sys
import runpy
import gzip
import csv
from pathlib import Path
from util import iv, out, table, save
from compare import roots, check, interval
import numpy as np

dst = Path("work/persist/port")


def build():
    dst.mkdir(parents=True, exist_ok=True)
    runpy.run_path("search-study/iii/port.py", init_globals={"port_destination": dst})
    for filename in ["study.rs", "panel.rs", "channels.rs"]:
        src = (iv / filename).read_text()
        if filename == "channels.rs":
            for a, b in [
                (
                    "mcts::Config::new(30)",
                    "mcts::Config::new(std::env::args().nth(3).unwrap().parse().unwrap())",
                ),
                ("673201", "674801"),
                (
                    "let w: Weights = line",
                    "if arm == 2 || arm == 3 {continue;} let w: Weights = line",
                ),
            ]:
                assert src.count(a) == 1
                src = src.replace(a, b)
        (dst / filename).write_text(src)
    driver = Path("search-study/iii/crossgame.rs").read_text().split("fn main()")[0]
    driver += "mod study; mod panel; mod channels; fn main(){channels::matches(std::env::args().nth(2).unwrap().parse().unwrap())}"
    (dst / "main.rs").write_text(driver)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "codegen-units=1",
            "-O",
            "main.rs",
            "-o",
            "play",
        ],
        cwd=dst,
        check=True,
    )


def panels():
    """Same random-start protocol as the locked study, two more disjoint panels."""
    import random
    from compare import seeds, sym, flipped, options
    from games import replay, initial
    from transfer import bit

    def key(board):
        return sym(*(bit(i for i in board if board[i] == color) for color in (1, -1)))

    known = set()
    for p in [
        *Path("search-study/iii/records/transfer/s1024").glob("*.exposures"),
        *(iv / f"results/{s}/roots.txt" for s in seeds),
        *(iv / f"results/channels/{i}.roots" for i in range(3)),
    ]:
        known.update(
            sym(*map(int, line.split())) for line in p.read_text().splitlines()
        )
    for panel in roots(True).values():
        for path in panel.values():
            b, side = replay(8, bytes.fromhex(path))
            assert side == 1
            known.add(key(b))
    batches = {}
    for name, offset in [("fresh", 5000), ("impact", 6000)]:
        rng = random.Random(671202 + offset)
        batch = {}
        while len(batch) < 128:
            b = initial(8)
            moves = []
            for i in range(16):
                side = (-1) ** i
                legal = options(b, side)
                if not legal:
                    break
                a = rng.choice(legal)
                b.update(dict.fromkeys([a, *flipped(b, side, a)], side))
                moves.append(a)
            if len(moves) < 16 or not options(b, 1) or key(b) in known:
                continue
            known.add(key(b))
            batch[offset + len(batch)] = bytes(moves).hex()
        batches[name] = batch
    return batches


def main():
    subprocess.run(
        ["shasum", "-a", "256", "-c", str(iv / "results/channels/freeze.txt")],
        check=True,
    )
    if "run" in sys.argv:
        build()
    batch = panels()["fresh"]
    save("openings.txt", "".join(f"{j} {s}\n" for j, s in batch.items()))
    arms = [0, 1, 4, 5, 6]
    rows = []
    for sims in [30, 100, 300]:
        scores = np.full((3, 5, len(batch), 2), -1)
        for k in range(3):
            file = f"uct{sims}-{k}.gz"
            if not (out / file).exists():
                assert "run" in sys.argv
                raw = subprocess.check_output(
                    [dst / "play", "match", str(k), str(sims)],
                    input=(out / "openings.txt").read_bytes(),
                )
                save(file, gzip.compress(raw, mtime=0))
            with gzip.open(out / file, "rt") as f:
                for r in csv.reader(f):
                    j, a, side, z = map(int, r[:4])
                    assert (
                        side in (0, 1)
                        and r[4].startswith(batch[j])
                        and check(r[4], side, None) == z
                    )
                    idx = k, arms.index(a), j - 5000, side
                    assert scores[idx] == -1
                    scores[idx] = z
            print(sims, k, "verified", flush=True)
        assert scores.min() >= 0
        data = scores.sum(axis=3) * 25
        for i, name in enumerate(["entry", "plain", "once", "closure", "truncated"]):
            x = data[:, i]
            rows.append(
                [
                    sims,
                    name,
                    *interval(x.mean(axis=0).tolist()),
                    *(
                        v
                        for j in [4, 1, 0]
                        for v in interval((x - data[:, j]).mean(axis=0).tolist())
                    ),
                    *x.mean(axis=1),
                ]
            )
    table(
        "strength.csv",
        "uct arm score lo hi vs_truncated t_lo t_hi vs_plain p_lo p_hi vs_entry e_lo e_hi h1 h2 h3",
        rows,
    )


if __name__ == "__main__":
    main()
