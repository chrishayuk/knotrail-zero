"""Reopen the archived bridge fit and log all 64 proposals per coordinate."""

import sys
import shutil
import subprocess
import tempfile
from pathlib import Path
from statistics import median

from paired import out, dest, scratch, put, read
from data import w, sha
from bridge import task
from run import parse


def compile_probe():
    d = scratch / "native"
    d.mkdir(exist_ok=True)
    for src in (w / "native").glob("*.rs"):
        shutil.copyfile(src, d / src.name)
    assert "zero-vi-syllabus/conditions-1" in (d / "main.rs").read_text()
    f = d / "consume.rs"
    a, b = f.read_text().split("fn propose_six(")
    needle = "let (grad, _) = derivative(&logits, y, sizes);"
    assert b.count(needle) == 1
    b = b.replace(
        needle,
        needle
        + "\ntrace_menu(x,&terms,sizes,&bank,&curv,&grad);if wave==0 && v.len()==1 { solo(x,&terms,sizes,&grad); }",
    )
    f.write_text(
        a
        + "fn propose_six("
        + b
        + "\n"
        + Path(__file__).with_name("probe.rs").read_text()
    )
    (dep,) = Path("target/release/deps").glob("libknotrail-*.rlib")
    args = [
        "--edition=2021",
        "--cfg",
        "reuse",
        d / "main.rs",
        "-L",
        dep.parent,
        "--extern",
        f"knotrail={dep}",
    ]
    subprocess.run(
        [
            "clippy-driver",
            *args,
            "-Dwarnings",
            "--emit",
            "metadata",
            "-o",
            scratch / "check.rmeta",
        ],
        check=True,
    )
    subprocess.run(
        ["rustc", *args, "-O", "-Ccodegen-units=1", "-o", scratch / "trace"], check=True
    )


def trace(h):
    expected = read(out / f"bridge/{h}-reuse.gz")
    data, _, _ = task(h, "reuse")
    assert sha(data) == expected["input"]
    with tempfile.TemporaryDirectory(dir=scratch) as name:
        d = Path(name)
        shutil.copy2(scratch / "trace", d / "trace")
        (d / "input").write_bytes(data)
        subprocess.run(
            ["./trace", "vi-init", "state", "P", "input"],
            cwd=d,
            check=True,
            capture_output=True,
        )
        (d / "input").unlink()
        panels = []
        for tick in (1, 2):
            p = subprocess.run(
                ["./trace", "vi-step", "state", "1"],
                cwd=d,
                check=True,
                capture_output=True,
                text=True,
            )
            hist = expected["history"][tick]
            assert parse(p.stdout) == [hist]
            if tick == 1:
                solo = [
                    list(map(int, r.split()[1:]))
                    for r in p.stderr.splitlines()
                    if r.startswith("solo ")
                ]
                assert all(r[4] == expected["history"][0]["loss"] for r in solo)
                assert len(solo) == 2 * sum(g >= 0 for g in expected["gates"])
                put(dest / f"solo-{h}.json", solo)
            rows = [
                r.split()[1:] for r in p.stderr.splitlines() if r.startswith("scan ")
            ]
            assert len(rows) == 512, len(rows)
            group = {}
            for i, row in enumerate(rows):
                tag = tuple(map(int, row[:3]))
                rank = int(row[3])
                if rank == 1:
                    assert list(tag) == hist["offer"][i // 64][:3]
                c = list(map(int, row[6:]))
                v = group.setdefault(
                    tag, dict(feature=tag, counts=c, ranks=[], merit=[])
                )
                assert c == v["counts"]
                v["ranks"].append(rank)
                v["merit"].append(float(row[4]) / float(row[5]))
            assert len(group) == 64
            panels.append(list(group.values()))
        put(dest / f"scan-{h}.gz", panels)
        print("reproduced", h, flush=True)


def report():
    ids = sorted({(r["k"], r["node"]) for r in read(out / "certificates.json.gz")})
    rows = []
    controls = []
    for h in range(12):
        ds = read(out / f"bridge/{h}-reuse.gz")
        k = ds["source"]
        earlier = read(out / f"run-{k}-D-32.json.gz")[-1]["terms"]
        scan = read(dest / f"scan-{h}.gz")
        for tag in [t["feature"] for t in scan[0] if t["feature"][2] >= 0]:
            cells = [t for menu in scan for t in menu if t["feature"] == tag]
            assert len(cells) == 2 and cells[0]["counts"] == cells[1]["counts"]
            controls.append(
                (min(min(t["ranks"]) for t in cells), cells[0]["counts"][1])
            )
        for source, node in ids:
            if source != k:
                continue
            i = next(i for i, r in enumerate(earlier) if r[0] == node)
            tag = earlier[i][1:4]
            cells = [t for menu in scan for t in menu if t["feature"] == tag]
            assert len(cells) == 2
            row = dict(
                source=k,
                node=node,
                h=h,
                tag=tag,
                counts=cells[0]["counts"],
                best_rank=min(min(t["ranks"]) for t in cells),
                closest=max(max(t["merit"]) for t in cells),
                selected=sum(t["ranks"].count(1) for t in cells),
                parent_offers=sum(t["feature"][2] == i for menu in scan for t in menu),
            )
            rows.append(row)
    put(dest / "certified.json", rows)
    effects = []
    for h in range(12):
        singles = read(dest / f"solo-{h}.json")
        for a, b in zip(singles[::2], singles[1::2], strict=True):
            assert a[:2] == b[:2] and a[2] >= 0 and b[2] == -1 and a[4] == b[4]
            cert = next(
                (r["node"] for r in rows if r["h"] == h and r["tag"] == a[:3]), None
            )
            effects.append([h, cert, a[4] - min(a[5:]), b[4] - min(b[5:])])
    for typ in (True, False):
        group = [t for t in effects if bool(t[1]) == typ]
        print(
            "certified, n, beneficial gated, flat, better than flat and entry",
            typ,
            len(group),
            sum(t[2] > 0 for t in group),
            sum(t[3] > 0 for t in group),
            sum(t[2] > max(0, t[3]) for t in group),
        )
    print("isolated", [t for t in effects if t[1]])

    for r in rows:
        print(
            r["source"],
            r["node"],
            r["counts"],
            r["best_rank"],
            round(r["closest"], 4),
            r["selected"],
            r["parent_offers"],
        )
    print(
        "terms, selected, median varying rows",
        len(controls),
        sum(i == 1 for i, v in controls),
        median(v for i, v in controls),
    )


if __name__ == "__main__":
    if "build" in sys.argv:
        compile_probe()
    if "scan" in sys.argv:
        for h in range(12):
            trace(h)
    report()
