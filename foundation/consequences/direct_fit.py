"""Learn a local adjustment to Foundation 1 Direct without a second policy at inference."""

from base import check_load, train, lab, dest, exclusion, load, write, digest, mark
from world import ask, context
from collect import fresh
from evidence import direct
from random import Random
from hashlib import sha256
from pathlib import Path
import subprocess
import shutil

native = lab / "native"
exe = native / "offers"


def build():
    native.mkdir(exist_ok=True)
    for p in Path("work/othello").glob("*.rs"):
        shutil.copyfile(p, native / p.name)
    f = native / "main.rs"
    main = f.read_text().split("fn main()")[0]
    before = "fn propose(&self, s: State, moves: &[u8], k: usize) -> u8"
    assert main.count(before) == 1
    text = main.replace(
        before,
        before.replace("propose", "top_two").replace("-> u8", "-> (u8,u8,i64,i64,i64)"),
    )
    body = (
        text[: text.index("        if y > cut {")]
        + """
        let (first,second)=if y>cut {(b,a)} else {(a,b)};
        (first,second,(gap*1000000.).round() as i64,(y>cut) as i64,
            ((y-cut).abs()*1000000.).round() as i64)
    }
}
"""
    )
    f.write_text(
        body
        + main[main.index("fn dot(") :]
        + Path("foundation/consequences/offers.rs").read_text()
    )
    pins = {p.name: sha256(p.read_bytes()).hexdigest() for p in native.glob("*.rs")}
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "codegen-units=1",
            "-O",
            "main.rs",
            "-o",
            "offers",
        ],
        cwd=native,
        check=True,
    )
    write(dest / "native.json", pins)


def offer(b, p, seed=None):
    query = " ".join(
        str(sum(1 << i for i, v in enumerate(b) if v == side)) for side in "BW"
    )
    if seed is not None:
        query += " " + str(seed)
    a, c, gap, swapped, confidence, *y = map(int, ask([str(exe)], query).split())
    assert a != c and len(y) == (12 if seed is not None else 0)
    x = context("o", b, p, [a, c])
    return [a, c], [gap, swapped, confidence] + x[3:], y


def teach(h, seen):
    rng = Random(353000 + h)
    rows = []
    for i in range(768):
        if i % 128 == 0:
            check_load()
        p, b = fresh(rng, seen, rng.randint(20, 44))
        seed = rng.getrandbits(63)
        a, x, y = offer(b, p, seed)
        assert a[0] == direct("o", b, p, 0)
        rows.append(
            dict(id=bytes(p).hex(), actions=a, features=x, outcomes=y, seed=seed)
        )
    return rows


def acquire(seen, start=0, name="solo"):
    archive = {}
    fits = {}
    for h in range(start, start + 6):
        path = lab / f"direct{h}.gz"
        if not path.exists():
            write(path, teach(h, seen.copy()))
        rows = load(path)
        for r in rows:
            mark(seen, bytes.fromhex(r["id"]), True)
        archive[str(h)] = rows
        fits[str(h)] = train(
            "o", h, "solo", [{k: v for k, v in r.items() if k != "seed"} for r in rows]
        )
    write(dest / f"{name}-lessons.gz", archive)
    write(dest / f"{name}.gz", fits)
    write(dest / f"{name}-seal.json", {k: digest(v) for k, v in fits.items()})


if __name__ == "__main__":
    build()
    acquire(exclusion())
