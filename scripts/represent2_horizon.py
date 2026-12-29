"""A new rule program trained on finite-horizon outcomes of Zero's own games."""

from pathlib import Path
import subprocess
from hashlib import sha256
from io import StringIO
import csv
import json
from represent2_self import (
    seeds,
    lab,
    out,
    anchors,
    key,
    record,
    mirror,
    engine,
    ledger,
)

area = lab.parent / "horizon"
area.mkdir(exist_ok=True)
teacher = "target/release/examples/relations_horizon"


def collect(seed):
    banned = set((lab / "exclude.txt").read_text().splitlines())
    observations = [
        r.split()[1] for r in (lab / f"{seed}.visits").read_text().splitlines()
    ]
    states = [s for s in observations if key(s) not in banned]
    path = area / f"{seed}.moves"
    if not path.exists():
        val = subprocess.check_output(
            [teacher], input="\n".join(states) + "\n", text=True
        )
        record(path, val)
    cases = {j: [] for j in range(1, 5)}
    work = {j: 0 for j in cases}
    lines = path.read_text().splitlines()
    assert len(lines) == 4 * len(states)
    for i, r in enumerate(lines):
        d, s, m, n = r.split()
        k = int(d)
        assert s == states[i // 4] and k == 1 + i % 4 and "1" in m
        assert all((m[j] == "X") == (s.count(str(j)) == 6) for j in range(7))
        work[k] += int(n)
        if "0" in m:
            cases[k] += [f"0 {s} {m}\n", f"0 {s.translate(mirror)} {m[::-1]}\n"]
    for k, seq in cases.items():
        src = area / f"{seed}-{k}.txt"
        record(src, "".join(seq))
        yield k, src, len(states), len(seq) // 2, work[k]


def fit():
    manifest = {}
    rows = StringIO()
    writer = csv.writer(rows, lineterminator="\n")
    writer.writerow(
        "seed horizon input states decisions transitions program_bytes sha256".split()
    )
    for seed in seeds:
        for k, data, n, used, steps in collect(seed):
            for inputs in ("spread", "raw"):
                shapes = anchors(seed) if inputs == "spread" else "-"
                name = f"depth-{seed}-{k}-{inputs}"
                program = area / name
                cmd = [
                    engine,
                    "gate",
                    str(data),
                    inputs,
                    shapes,
                    "80",
                    "0",
                    str(program),
                ]
                output = subprocess.check_output(cmd, text=True)
                record(out / (name + ".txt"), output)
                path = program.with_suffix(".rules")
                content = path.read_bytes()
                writer.writerow(
                    [
                        seed,
                        k,
                        inputs,
                        n,
                        used,
                        steps,
                        len(content),
                        sha256(content).hexdigest(),
                    ]
                )
                if inputs == "spread":
                    manifest[f"h{seed}-{k}"] = [
                        str(lab / f"{seed}-acquired.diag.initial"),
                        "share",
                        str(path),
                    ]
                print(name, used, steps, output.strip(), flush=True)
    record(out / "horizon.csv", rows.getvalue())
    record(out / "horizon.json", json.dumps(manifest, indent=2) + "\n")
    ledger(
        "horizon",
        sorted(area.iterdir())
        + [
            out / f
            for f in (
                "horizon.csv",
                "horizon.json",
                "preservation.md",
                "selfplay.sha256",
                "transfer.sha256",
            )
        ]
        + [
            Path("examples/relations_horizon.rs"),
            Path("scripts/represent2_horizon.py"),
        ],
    )


if __name__ == "__main__":
    fit()
