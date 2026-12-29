"""Fit high-precision lists, and compare early execution with residual refitting."""

import subprocess
import sys
from represent2_fit import Arm, trial, moves
from represent2_scores import development, table
from represent2_depth import lab, root
from privileged_data import save


def name_of(kind, rate):
    return f"gate-{kind}-{rate}"


def gate(kind, rate):
    name = name_of(kind, rate)
    args = Arm(kind).command(name)
    cmd = [args[0], "gate", *args[2:5], "80", str(rate / 1000), str(lab / name)]
    data = subprocess.check_output(cmd, text=True)
    save(root / (name + ".txt"), data)
    print(name, data, flush=True)
    return name


def fit():
    dev = development()
    rows = []
    for kind, rate in [("mixed", 0), ("spread", 0), ("mixed", 10), ("raw", 10)]:
        name = gate(kind, rate)
        if not (lab / (name + ".rules")).stat().st_size:
            continue
        arm = Arm(kind, data=name)
        cmd = arm.command(name)
        if not (lab / (name + ".diag")).exists():
            trial(name, cmd)
        cases = len((lab / (name + ".txt")).read_text().splitlines())
        for base in [kind, name]:
            for ext in (".initial", ""):
                for use in [False, True]:
                    path = lab / (base + ".diag" + ext)
                    args = [cmd[0], "play", str(path), "share"]
                    if use:
                        args.append(str(lab / (name + ".rules")))
                    correct = moves(args, dev)
                    rows.append(
                        [
                            name,
                            base,
                            ext == ".initial",
                            use,
                            cases,
                            correct,
                            len(dev),
                            round(100 * correct / len(dev), 4),
                        ]
                    )
    table("gates", "gate fit initial active residual optimal n pct", rows)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        gate(sys.argv[1], int(sys.argv[2]))
    else:
        fit()
