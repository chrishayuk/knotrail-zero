from lab import g, work, out, base, load, ask
from foundation.observe.learn import freeze
import hashlib
import shutil
import json
import subprocess


def build():
    src = work / "native"
    target = work / "partition"
    target.mkdir(exist_ok=True)
    for name, pin in g.load(out / "native.json").items():
        assert hashlib.sha256((src / name).read_bytes()).hexdigest() == pin
        shutil.copyfile(src / name, target / name)
    p = target / "main.rs"
    text = (
        p.read_text()
        .replace("for tape in 0..=8 {", "for tape in 0..=16 {")
        .replace(
            "let mut q = ENV.play(&s, mv);",
            "let mut q = ENV.play(&s, mv);let mut divided=false;",
        )
        .replace(
            "seat as u64 * 16 + tape,",
            "if tape>8 { 40+seat as u64*16+tape } else { seat as u64 *16+tape },",
        )
        .replace(
            "let a = if tape > 0 && who != seat",
            """let a = if tape>8 && !divided && who!=seat && ENV.moves(&q).as_slice().len()>1 {
        divided=true;
        partition(q,seed,seat,tape,&mut rng)
        } else if tape > 0 && who != seat""",
        )
    )
    assert "partition(q" in text
    p.write_text(text + (base / "partition.rs").read_text())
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
    return hashlib.sha256(p.read_bytes()).hexdigest()


def new_roots(cross=False):
    from foundation.judgement.panels import excluded
    from lab import old

    used = excluded()
    for name in ["exam0", "exam1", "test0", "test1"] + [
        f"teach{h}" for h in range(6, 24)
    ]:
        for r, _ in g.load(old / f"{name}.gz"):
            g.mark(used, bytes.fromhex(r), True)
    for stage, ids in [
        ("discovery", range(8)),
        ("private", range(8)),
        ("exam", (8, 9)),
    ]:
        for h in ids:
            for r, _, _ in load(stage, h):
                g.mark(used, bytes.fromhex(r), True)
    seeds = (7862001, 7862002)
    if cross:
        seeds = (7863001, 7863002)
        for h in range(2):
            for r, _, _ in load("confirm", h):
                g.mark(used, bytes.fromhex(r), True)
    for i, seed in enumerate(seeds):
        rng = g.Random(seed)
        yield (
            i,
            [
                (bytes(g.fresh(rng, used, 8 + 8 * (j % 2))[0]).hex(), seed * 1000 + j)
                for j in range(256)
            ],
        )


def generate(pin, stage, target):
    for h, roots in new_roots(stage == "cross"):
        records = []
        for j in range(0, len(roots), 8):
            file = work / f"{stage}{h}-{j}.gz"
            batch = roots[j : j + 8]
            if not file.exists():
                rec = [
                    [
                        r,
                        seed,
                        json.loads(ask([str(work / target / "tapes")], f"{r} {seed}")),
                    ]
                    for r, seed in batch
                ]
                g.write(file, [pin, g.digest(rec), rec])
            s, d, rec = g.load(file)
            assert (
                s == pin and d == g.digest(rec) and batch == [(r, i) for r, i, _ in rec]
            )
            records += rec
        g.write(out / f"{stage}{h}.gz", records)
        print(h, flush=True)


if __name__ == "__main__":
    assert freeze() == g.load(out / "freeze.json")
    pin = build()
    g.write(
        out / "confirm.json",
        dict(source=pin, models=g.digest(g.load(out / "investigation.json"))),
    )
    generate(pin, "confirm", "partition")
