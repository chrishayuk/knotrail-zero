"""One observation per independent game. Export the fixed lesson and disconnect."""

from common_acq import lab, out, save, store, sha
from observe import chunks
from games import game, replay
from rounds import options, state
from compare import sym
from ocup import engine
from pathlib import Path
import subprocess
import shutil
import gzip
import random
import io
import numpy as np


def build():
    source = Path("work/twin/othello")
    for p in source.glob("*.rs"):
        shutil.copy(p, lab / p.name)
    p = lab / "main.rs"
    text = p.read_text()
    key = "(u.best().0, u.sims)"
    assert text.count(key) == 1
    p.write_text(
        text.replace(key, 'for (m,n,_) in u.moves(){print!("{m} {n} ");}' + key)
    )
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            p,
            "-o",
            lab / "teach",
        ],
        check=True,
    )


def examples(k, seen):
    rng = random.Random(746000 + k)
    for i in range(6144):
        while True:
            p = game(8, rng, False)
            if not p:
                continue
            count = 54 if i % 3 != 2 else rng.randint(12, 53)
            t = 0
            while count:
                count -= p[t] >= 0
                t += 1
            b, s = replay(8, p[:t])
            if len(options(b, s)) < 2:
                continue
            pos = state(b, s)
            key = sym(*pos)
            if key in seen:
                continue
            seen.add(key)
            yield pos, bytes(64 if x < 0 else x for x in p[:t]).hex()
            break


def collect(k, seen):
    boards, paths = map(list, zip(*examples(k, seen)))
    mats = list(chunks(boards, k))
    raw = {h: np.concatenate([b[h] for b in mats]) for h in ["x", "f", "m"]}
    raw["r"] = np.concatenate([b["r"] + 256 * j for j, b in enumerate(mats)])
    top = np.concatenate([b["m"][b["lead"]] for b in mats])
    req = [
        (*pos, 747000 + 10000 * k + i, 0, 100, 0, int(top[i]), 0)
        for i, pos in enumerate(boards)
    ]
    data = "".join(" ".join(map(str, r)) + "\n" for r in req)
    lines = subprocess.check_output([lab / "teach"], input=data, text=True).splitlines()
    check = engine(req[:64])
    rec = []
    counts = []
    for i, (path, row) in enumerate(zip(paths, lines, strict=True)):
        values = list(map(int, row.split()[:-1]))
        moves = values[:-2:2]
        visits = values[1:-2:2]
        assert sum(visits) == 99 and values[-1] == 100 and values[-2] in moves
        if i < 64:
            assert values[-2] == check[i][0]
        counts.extend(visits)
        rec.append(f"{path} {top[i]} " + " ".join(map(str, values)) + "\n")
        assert moves == raw["m"][len(counts) - len(moves) : len(counts)].tolist()
    raw["count"] = np.array(counts, np.uint8)
    raw["f"] = np.packbits(raw["f"], axis=1, bitorder="little")
    raw["six"] = np.array([i % 3 != 2 for i in range(len(paths))])
    buf = io.BytesIO()
    np.savez_compressed(buf, **raw)
    save(f"lessons-{k}.gz", gzip.compress("".join(rec).encode(), mtime=0))
    save(f"features-{k}.npz", buf.getvalue())
    print("frozen", k, len(paths), len(counts), flush=True)


if __name__ == "__main__":
    build()
    seen = set()
    for k in range(3):
        collect(k, seen)
    store(
        "seal.json",
        {
            f.name: sha(f)
            for pattern in ["features-*.npz", "lessons-*.gz"]
            for f in out.glob(pattern)
        },
    )
