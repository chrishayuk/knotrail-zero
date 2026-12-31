"""Immutable panels and separate views for observations, outcomes and examination."""

import sys
from pathlib import Path
import subprocess
import hashlib
import shutil
import json

sys.path.insert(0, "foundation/judgement")
from judge_data import g, out as old
from foundation.judgement.panels import excluded
from origins import lab as native
from world import ask

base = Path("foundation/observe")
out = base / "results"
work = Path("work/observe")


def build():
    target = work / "native"
    target.mkdir(parents=True, exist_ok=True)
    for p in (native / "native").glob("*.rs"):
        shutil.copyfile(p, target / p.name)
    main = target / "main.rs"
    assert (
        hashlib.sha256(main.read_bytes()).hexdigest()
        == g.load(Path("foundation/ancestry/results/pin.json"))["source"]
    )
    main.write_text(
        main.read_text().split("fn main()")[0] + (base / "tapes.rs").read_text()
    )
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "codegen-units=1",
            "-O",
            "main.rs",
            "-o",
            "tapes",
        ],
        cwd=target,
        check=True,
    )
    g.write(
        out / "native.json",
        {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in target.glob("*.rs")
        },
    )


def starts():
    seen = excluded()
    for name in ["exam0", "exam1", "test0", "test1"] + [
        f"teach{h}" for h in range(6, 24)
    ]:
        for r, _ in g.load(old / f"{name}.gz"):
            g.mark(seen, bytes.fromhex(r), True)
    for h, seed, count in [(i, 7860000 + i, 128) for i in range(8)] + [
        (8, 7861001, 256),
        (9, 7861002, 256),
    ]:
        rng = g.Random(seed)
        yield (
            h,
            [
                (bytes(g.fresh(rng, seen, 8 + 8 * (j % 2))[0]).hex(), seed * 1000 + j)
                for j in range(count)
            ],
        )


def query(r, seed):
    return json.loads(ask([str(work / "native/tapes")], f"{r} {seed}"))


def generate(part):
    for h, roots in starts():
        if (h >= 8) != (part == "exam"):
            continue
        if h < 8:
            roots = roots[:64] if part == "discovery" else roots[64:]
        panel = []
        for k in range(0, len(roots), 8):
            block = roots[k : k + 8]
            file = work / f"{part}{h}-{k}.gz"
            stamp = g.digest([block, g.load(out / "native.json")])
            if not file.exists():
                records = [[r, seed, query(r, seed)] for r, seed in block]
                g.write(file, [stamp, g.digest(records), records])
            ck, d, rec = g.load(file)
            assert (
                ck == stamp
                and d == g.digest(rec)
                and [(r, i) for r, i, _ in rec] == block
            )
            panel += rec
        g.write(out / f"{part}{h}.gz", panel)
        print(part, h, len(panel), flush=True)


def load(part, h):
    return g.load(out / f"{part}{h}.gz")


def offers(panel):
    for j, (root, seed, seats) in enumerate(panel):
        for seat, z in enumerate(seats):
            if len(z) > 2:
                yield j, seat, z


def gains(z):
    return [(b[1] - a[1]) / 2 for a, b in zip(z[5][::2], z[5][1::2])]


def coarse(z):
    _, n, _, x, _, _ = z
    return [int(n <= 28), int(x[0] <= 100000), x[1], int(x[2] <= 250000)]
