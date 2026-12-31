"""Zero owns the environment. Disjoint from OBSERVE and all linked start exclusions."""

import sys
import subprocess
import hashlib
import json
import shutil
from pathlib import Path

sys.path.insert(0, "foundation/observe")
from lab import g, work as prior, out as receipts, old, excluded, load as prev

D = Path("foundation/investigate")
out = D / "results"
work = Path("work/investigate")


def build():
    target = work / "native"
    target.mkdir(exist_ok=True, parents=True)
    for name, h in g.load(receipts / "native.json").items():
        src = prior / "native" / name
        assert hashlib.sha256(src.read_bytes()).hexdigest() == h
        shutil.copyfile(src, target / name)
    p = target / "main.rs"
    p.write_text(p.read_text().split("fn main()")[0] + (D / "query.rs").read_text())
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "main.rs",
            "-o",
            "query",
        ],
        cwd=target,
        check=True,
    )
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in target.glob("*.rs")
    }


def roots():
    used = excluded()
    for name in ["exam0", "exam1", "test0", "test1"] + [
        f"teach{h}" for h in range(6, 24)
    ]:
        for r, _ in g.load(old / f"{name}.gz"):
            g.mark(used, bytes.fromhex(r), True)
    for kind, ids in [
        ("discovery", range(8)),
        ("private", range(8)),
        ("exam", (8, 9)),
        ("confirm", range(2)),
        ("cross", range(2)),
    ]:
        for i in ids:
            for r, _, _ in prev(kind, i):
                g.mark(used, bytes.fromhex(r), True)
    for i in range(10):
        seed = 7871100 + i if i < 6 else 7872100 + i - 6
        opp = 1 if i < 6 else 0 if i < 8 else 2
        rng = g.Random(seed)
        yield (
            i,
            opp,
            [
                (bytes(g.fresh(rng, used, 8 + 8 * (j % 2))[0]).hex(), seed * 1000 + j)
                for j in range(192 if i < 6 else 128)
            ],
        )


def query(opp, group):
    lines = "".join(f"{r} {seed} {opp}\n" for r, seed in group)
    a = subprocess.check_output(
        [work / "native/query"], input=lines, text=True, timeout=90
    ).splitlines()
    assert len(a) == len(group)
    return [[r, seed, json.loads(s)] for (r, seed), s in zip(group, a)]


def panel(i):
    return g.load(out / f"panel{i}.gz")


if __name__ == "__main__":
    test = sys.argv[1] == "exam"
    if test:
        from policy import seal

        assert seal() == g.load(out / "freeze.json")
    pin = build()
    g.write(out / "native.json", pin)
    for i, opp, rs in roots():
        if (i >= 6) != test:
            if not test:
                break
            continue
        records = []
        for k in range(0, len(rs), 8):
            part = rs[k : k + 8]
            path = work / f"block{i}-{k}.gz"
            stamp = g.digest([pin, opp, part])
            if not path.exists():
                rows = query(opp, part)
                g.write(path, [stamp, g.digest(rows), rows])
            sig, ck, rows = g.load(path)
            assert (
                sig == stamp
                and ck == g.digest(rows)
                and part == [(r, s) for r, s, _ in rows]
            )
            records += rows
        g.write(out / f"panel{i}.gz", records)
        print(i, len(records), flush=True)
