"""Read only the chosen architecture and schedule, never diagnostic weights."""

from pathlib import Path
import json
import subprocess
import time
from represent2_self import anchors, lab, out, engine, record, seeds, ledger


def fit(design, seed, variant):
    raw = variant != "acquired"
    path = lab / f"{seed}-{variant}.diag"
    data = lab / f"{seed}.txt"
    # Use the same independent shuffle seed on both arms.
    cmd = design["command"]
    kind = cmd[3]
    order = cmd[7]
    shape = anchors(seed) if cmd[4] != "-" else "-"
    if raw:
        kind, shape = "raw", "-"
    # Even an induced early-return list must be learned from scratch.
    gate = design["gate"]
    prefix = lab / f"{seed}-rule"
    residual = Path(cmd[2]).stem.startswith("gate-")
    if not raw and (gate or residual):
        rate = int((gate or Path(cmd[2]).stem).split("-")[-1])
        rule = [
            engine,
            "gate",
            str(data),
            kind,
            shape,
            "80",
            str(rate / 1000),
            str(prefix),
        ]
        r = subprocess.run(rule, text=True, capture_output=True, check=True)
        record(out / f"self-rules-{seed}.txt", r.stdout)
        if residual:
            data = prefix.with_suffix(".txt")
    spec = (
        ["256", "4", "16", "1e-05", "learn"]
        if variant == "local"
        else [cmd[6], order, *cmd[8:11]]
    )
    args = [engine, "fit", str(data), kind, shape, str(seed + 100), *spec, str(path)]
    print(" ".join(args), flush=True)
    if not path.is_file():
        t = time.monotonic()
        p = subprocess.run(args, text=True, capture_output=True, check=True)
        record(
            lab / f"{seed}-{variant}.log", " ".join(args) + "\n" + p.stderr + p.stdout
        )
        print(seed, variant, time.monotonic() - t, flush=True)
    assert (lab / f"{seed}-{variant}.log").read_text().splitlines()[0] == " ".join(args)


if __name__ == "__main__":
    design = json.loads((out / "design.json").read_text())
    for seed in seeds:
        for variant in ["local", "matched", "acquired"]:
            fit(design, seed, variant)
    ledger(
        "transfer",
        sorted(
            p
            for p in lab.iterdir()
            if p.suffix in [".diag", ".initial", ".rules", ".log"]
        ),
    )
