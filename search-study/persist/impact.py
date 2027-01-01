"""Exploratory follow-up with a separately fitted score adjustment."""

import hashlib
import subprocess
import sys
import gzip
import csv
from pathlib import Path
from util import root, iv, out, table, save
from mine import direction, offsets
from transfer import bit
from assess import levels
import qualify
from compare import check, interval
import numpy as np


def build():
    dst = Path("work/persist/impact")
    qualify.dst = dst
    qualify.build()
    rules = [x["2048"]["links"] for x in levels()]
    assert rules[0] == rules[1] == rules[2]
    model = rules[0]
    n = len(model)
    sites = [
        [
            bit(p for p in range(64) if a != p and direction(a, p) == (dy, dx))
            for dy, dx, *_ in model
        ]
        for a in range(64)
    ]
    (dst / "table.rs").write_text(
        f"const SITES:[[u64;{n}];64]={sites};\nconst OFFSETS:[(i8,i8);8]={offsets};\nconst PATTERNS:[[u8;8];{n}]={[r[2:] for r in model]};\n"
    )
    src = (iv / "channels.rs").read_text()
    for a, b in [
        ("let mask = prog.mask(r.s, arm);", "let mask=adjust(&prog,r.s,arm);"),
        (
            "let mask = prog.mask(s, if arm == 6 { 4 } else { arm });",
            "let mask=adjust(&prog,s,arm);",
        ),
        ("let w: Weights = line", "if arm<4 {continue;} let w: Weights = line"),
        ("673201", "674802"),
        ("channels/{k}.weights", "impact-{k}.weights"),
        ("search-study/iv/results/impact-", "search-study/persist/results/impact-"),
        ("channels/{k}.roots", "impact-{k}.roots"),
    ]:
        assert a in src, a
        src = src.replace(a, b)
    src += (root / "witness.rs").read_text().replace("//!", "//")
    src += """
fn adjust(prog:&Program,s:State,arm:usize)->u64{
if arm<4{return prog.mask(s,arm)}
let base=prog.mask(s,5);
if arm==4{base}else{witness(s,base,if arm==5{64}else{1})}
}
"""
    (dst / "channels.rs").write_text(src)
    f = dst / "study.rs"
    f.write_text(
        f.read_text().replace("search-study/iv/results", "search-study/persist/results")
    )
    f = dst / "main.rs"
    f.write_text(
        f.read_text().replace(
            "channels::matches",
            'if std::env::args().nth(1).unwrap()=="fit"{return channels::lessons(std::env::args().nth(2).unwrap().parse().unwrap());}channels::matches',
        )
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
            "play",
        ],
        cwd=dst,
        check=True,
    )


def main():
    exe = "work/persist/impact/play"
    if "fit" in sys.argv:
        build()
        for k in range(3):
            subprocess.run([exe, "fit", str(k)], check=True)
    digest = ""
    for k in range(3):
        old = iv / "results/channels"
        assert (out / f"impact-{k}.roots").read_bytes() == (
            old / f"{k}.roots"
        ).read_bytes()
        path = out / f"impact-{k}.weights"
        assert (
            path.read_text().splitlines()[4].split()[1:]
            == (old / f"{k}.weights").read_text().splitlines()[5].split()[1:]
        )
        digest += (
            hashlib.sha256(path.read_bytes()).hexdigest() + "  " + str(path) + "\n"
        )
    save("impact.sha256", digest)
    print("reproduced all original convergence weights", flush=True)
    if "fit" in sys.argv:
        return
    panels = qualify.panels()
    assert (out / "openings.txt").read_text() == "".join(
        f"{j} {s}\n" for j, s in panels["fresh"].items()
    )
    batch = panels["impact"]
    data = np.full((3, 3, 128, 2), -1)
    for k in range(3):
        name = f"impact-{k}.gz"
        if not (out / name).exists():
            assert "run" in sys.argv
            moves = "".join(f"{j} {s}\n" for j, s in batch.items())
            raw = subprocess.check_output([exe, "play", str(k)], input=moves.encode())
            save(name, gzip.compress(raw, mtime=0))
        with gzip.open(out / name, "rt") as f:
            for row in csv.reader(f):
                j, a, s, z = map(int, row[:4])
                assert row[4].startswith(batch[j]) and check(row[4], s, None) == z
                idx = k, a - 4, j - 6000, s
                assert data[idx] == -1
                data[idx] = z
    assert data.min() >= 0
    scores = data.sum(axis=3) * 25
    avg = scores.mean(axis=0)
    table(
        "impact.csv",
        "arm score lo hi vs_prior p_lo p_hi vs_once t_lo t_hi h1 h2 h3",
        [
            [
                arm,
                *interval(avg[i].tolist()),
                *interval((avg[i] - avg[0]).tolist()),
                *interval((avg[i] - avg[2]).tolist()),
                *scores[:, i].mean(axis=1),
            ]
            for i, arm in enumerate(["prior", "new", "once"])
        ],
    )


if __name__ == "__main__":
    main()
