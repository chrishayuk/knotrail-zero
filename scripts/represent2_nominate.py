"""Rank development scores only and specify the fresh fits to run."""

import csv
import sys
import json
from pathlib import Path
from represent2_scores import root, lab, table
from privileged_data import save, digest
from represent2_fit import trial

studies = "first spatial linked arity condition larger duels expanded repeats".split()
restarts = (307061, 307062)


def read_plan():
    return json.loads((root / "design.json").read_text())


def ranked():
    pool = {}

    def add(name, ext, mode, gate, n):
        path = lab / (name + ".diag" + ext)
        size = path.stat().st_size
        if gate:
            size += (lab / (gate + ".rules")).stat().st_size
        k = (name, ext, mode, gate)
        if k in pool:
            assert pool[k] == (int(n), size)
        pool[k] = (int(n), size)

    for source in studies:
        for row in csv.DictReader((root / f"{source}.csv").open()):
            name = row["name"]
            ext = ".initial" if row["fit"] == "initial" else ""
            assert digest(lab / (name + ".diag" + ext)) == row["sha256"]
            add(name, ext, row["scoring"], "", row["optimal"])
    for source in ("gates", "expanded-gates"):
        for row in csv.DictReader((root / f"{source}.csv").open()):
            add(
                row["fit"],
                ".initial" if row["initial"] == "True" else "",
                "share",
                row["gate"] if row["active"] == "True" else "",
                row["optimal"],
            )
    return sorted(
        [(*k, n, size) for k, (n, size) in pool.items()],
        key=lambda r: (-r[4], r[5], r[:4]),
    )


def nominate():
    rows = ranked()
    table("ranking", "name extension mode gate correct bytes", rows)
    name, ext, mode, gate, n, size = rows[0]
    cmd = (lab / (name + ".cmd")).read_text().splitlines()[0].split()
    assert cmd[0:2] == ["target/release/examples/relations", "fit"]
    info = dict(
        name=name,
        extension=ext,
        mode=mode,
        gate=gate,
        correct=n,
        size=size,
        command=cmd,
    )
    save(root / "design.json", json.dumps(info, indent=2) + "\n")
    print(info, flush=True)


def fit_again(cmd, name):
    if not Path(cmd[-1]).is_file():
        trial(name, cmd)
    assert (lab / f"{name}.cmd").read_text().splitlines()[0] == " ".join(cmd)


def replicas():
    info = read_plan()
    for i, seed in enumerate([int(info["command"][5]), *restarts]):
        for kind in ("repeat", "matched"):
            if kind == "repeat" and i == 0:
                continue
            name = f"{kind}-{i}"
            cmd = info["command"].copy()
            cmd[5] = str(seed)
            cmd[-1] = str(lab / (name + ".diag"))
            if kind == "matched":
                cmd[2] = str(lab / "examples.txt")
                cmd[3] = "duel-raw" if cmd[3].startswith("duel-") else "raw"
                cmd[4] = "-"
            fit_again(cmd, name)


if __name__ == "__main__":
    for action in sys.argv[1:]:
        {"nominate": nominate, "replicas": replicas}[action]()
