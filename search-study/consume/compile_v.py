"""Offline partial evaluation of an acquired direction table on a 64-bit board."""

from shared_v import work, study, res, table, store, digest
from catalog import setup
from fast import export
from certificate import adjacent, dirs
from coverage_v import grouped
from external import position
from functional import positions, replay, state
import numpy as np
import gzip
import json
from pathlib import Path
import subprocess
import sys
import random

root = work / "player"
exe = root / "packed"
stages = ["start", "offline", "later"]
implementations = ["seeded", "unseeded", "compiled"]


def read(d, v, step=1):
    valid = sum(1 << i for i in range(64) if adjacent(i, d, step) is not None)
    if not valid:
        return "0u64"
    shift = step * (8 * d[0] + d[1])
    assert 0 < abs(shift) < 64
    op = ">>" if shift > 0 else "<<"
    return f"((({v}) {op} {abs(shift)}) & {hex(valid)}u64)"


def generate():
    # No elements of the prediction table are taken from geometric verification.
    catalogs = json.loads((res / "catalogs.json").read_text())
    rows = catalogs["0-chain-512"]
    for k in range(3):
        assert catalogs[f"{k}-chain-512"] == rows
        assert [
            int(r.split()[2])
            for r in (res / f"survey-{k}.txt").read_text().splitlines()
            if r.startswith("adopt learned-chain ")
        ] == [512]
    rays = []
    parts = []
    for i, (y, x, *tests) in enumerate(rows):
        reach = " | ".join(read((y, x), "empty", n) for n in range(1, 8))
        rays.append(f"let ray{i} = {reach};")
        masks = [f"ray{i}", "ours", "!marked"]
        for d, bits in zip(dirs, tests, strict=True):
            assert 0 <= bits < 64
            if bits == 63:
                continue
            categories = [
                "empty",
                "ours & !marked",
                "theirs & !marked",
                "ours & marked",
                "theirs & marked",
            ]
            expr = (
                " | ".join(
                    f"({term})"
                    for bit, term in enumerate(categories, 1)
                    if bits >> bit & 1
                )
                or "0u64"
            )
            pred = read(d, expr)
            if bits & 1:
                pred = f"({pred} | !{read(d, 'u64::MAX')})"
            masks.append(pred)
        parts.append("possible |= " + " & ".join(masks) + ";")
    code = (
        (study / "packed.in")
        .read_text()
        .replace("@RAYS@", "\n".join(rays))
        .replace("@BLOCKS@", "\n".join(parts))
    )
    store("packed.rs", code)
    main = (root / "main.rs").read_text()
    prefix = main[: main.index("fn main()")].replace(
        "use std::collections::HashMap;", ""
    )
    needle = "if kind >= 60 {"
    assert prefix.count(needle) == 1
    prefix = prefix.replace(
        needle, "if kind == 70 { return packed(s.mine,s.theirs); } " + needle
    )
    clock = Path("search-study/twin/othello.rs").read_text()
    clock = clock[clock.index("fn cpu()") : clock.index("fn ab(")]
    (root / "packed.rs").write_text(
        prefix + main[main.index("fn entry(") :] + clock + code
    )
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "packed.rs",
            "-o",
            "packed",
        ],
        cwd=root,
        check=True,
    )


def execute(k, mode, boards):
    data = "".join(f"{a} {b}\n" for a, b in boards)
    return subprocess.check_output(
        [exe, str(k), mode], input=data, text=True
    ).splitlines()


def verify(rows, k, mode, boards, label):
    out = execute(k, mode, boards)
    assert len(out) == len(boards)
    rows.append(
        [
            k,
            label,
            len(boards),
            sum(int(s.split()[1]) for s in out),
            sum(int(s.split()[0]).bit_count() for s in out),
        ]
    )
    print(*rows[-1], flush=True)


def main():
    generate()
    measures = []
    checks = []
    for k in range(3):
        setup(k)
        models = json.loads((res / f"resumed-{k}.json").read_text())
        export(k, models, "compiled", [(i, n) for n in stages for i in [63, 67, 70]])
    rng = random.Random(939002)
    arbitrary = []
    for _ in range(65536):
        occupied = rng.getrandbits(64)
        a = rng.getrandbits(64) & occupied
        arbitrary.append((a, occupied ^ a))
    verify(checks, 0, "masks", arbitrary, "arbitrary")
    for tag, rows in grouped():
        boards = [
            (
                sum(1 << p for p, v in b.items() if v == 1),
                sum(1 << p for p, v in b.items() if v == -1),
            )
            for b, _, _ in rows
        ]
        verify(checks, 0, "test", boards, tag)
    openings = [state(replay(8, s)[0], 1) for s in positions(course=True)]
    endings = [position(s.split()[0]) for s in gzip.open(res / "course-end.gz", "rt")]
    for k in range(3):
        for tag, data in [("course", openings), ("late", endings)]:
            verify(checks, k, "test", data, tag)
            if "time" not in sys.argv:
                continue
            sample = data[:: len(data) // 512]
            assert len(sample) == 512
            for line in execute(k, "time", sample):
                rep, idx, dt = line.split()
                t, b = divmod(int(idx), 3)
                measures.append([tag, k, rep, stages[t], implementations[b], float(dt)])
    table("compile-check.csv", "k sample boards scores marks", checks)
    if "time" in sys.argv:
        key = "compiled" if "archive" in sys.argv else "compiled-check"
        table(key + "-raw.csv", "phase stream rep player method mean_us", measures)
        report = []
        for tag in ("course", "late"):
            for stage in stages:
                # Unrotate the order within each three-variant block.
                # Use explicit identities since the first variant varies each repetition.
                t = np.array(
                    [
                        [
                            r[-1]
                            for r in measures
                            if r[0] == tag and r[3] == stage and r[4] == method
                        ]
                        for method in implementations
                    ]
                ).reshape(3, 3, 18)
                q = np.median(t, axis=2)
                report.append(
                    [
                        tag,
                        stage,
                        *q.mean(1),
                        *(1 - q[2] / q[1]),
                        1 - q[2].mean() / q[1].mean(),
                    ]
                )
        table(
            key + ".csv",
            "phase player seeded_us unseeded_us compiled_us reduction0 reduction1 reduction2 reduction",
            report,
        )
        print("kernel", digest(res / "packed.rs"), flush=True)


if __name__ == "__main__":
    main()
