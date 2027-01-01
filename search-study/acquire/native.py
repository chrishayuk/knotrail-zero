"""Independent Knotrail acquisition and replay from a single closed repository file."""

from common_acq import out, lab, save, table
from offline import open_file, segment
import numpy as np
import gzip
import shutil
import subprocess
import tempfile
import sys

program = lab / "graph"
modes = ["flat", "promote", "protect", "choices", "reuse", "safe"]


def invoke(*args):
    return subprocess.check_output([program, *map(str, args)], text=True)


def seed(k):
    b = open_file(k)
    six = segment(b, b["six"])
    data = (
        np.bincount(six["r"]).astype(np.uint8).tobytes()
        + six["f"].T.tobytes()
        + six["count"].tobytes()
    )
    assert len(data) == 4096 + 264 * len(six["r"])
    return data


def run(k, a, count=12):
    name = f"native-{k}-{modes[a]}"
    if (out / (name + ".txt")).exists():
        return
    with tempfile.TemporaryDirectory(dir=lab) as directory:
        d = __import__("pathlib").Path(directory)
        archive = d / "state.sqlite"
        raw = d / "raw"
        raw.write_bytes(seed(k))
        invoke("init", archive, raw, a)
        raw.unlink()
        export = d / "checkpoint.sqlite"
        shutil.copyfile(archive, export)
        run = invoke("step", archive, count)
        if a % 3 == 1:
            half = count // 2
            prefix = invoke("step", export, half)
            closed = d / "resumed.sqlite"
            shutil.copyfile(export, closed)
            assert prefix + invoke("step", closed, count - half) == run
        if count == 12:
            save(
                name + ".sqlite.gz",
                gzip.compress(
                    archive.read_bytes(), compresslevel=3 if a >= 3 else 9, mtime=0
                ),
            )
            save(name + ".txt", run)
        print(name, run.splitlines()[-1], flush=True)


def parse(text):
    chosen = []
    history = []
    for row in text.splitlines():
        what, wave, j, *fields = row.split()
        if what == "offer":
            if int(j) == 0:
                offers = []
            offers.append(list(map(int, fields)))
        else:
            assert what == "step" and len(history) == int(wave)
            if j != "99":
                chosen.append(offers[int(j)])
            history.append(chosen.copy())
    return [[]] + history


def trace():
    rows = []
    for k in range(3):
        for mode in modes:
            bank = parse((out / f"native-{k}-{mode}.txt").read_text())
            for wave, terms in enumerate(bank):
                depth = {i: 0 for i in range(1, 264)}
                for node, a, b, neg, w, gain, new, lost in terms:
                    depth[node] = 1 + max(depth[a], depth[b])
                    assert gain > 0 and (mode not in ("protect", "safe") or lost == 0)
                assert mode not in ("flat", "choices") or max(depth.values()) <= 1
                rows.append(
                    [
                        k,
                        mode,
                        wave,
                        len(terms),
                        max(depth.values()),
                        sum(v > 1 for v in depth.values()),
                        sum(t[-2] for t in terms),
                        sum(t[-1] for t in terms),
                    ]
                )
    header = "fit mode step accepted depth nested gains losses"
    table("native-growth.csv", header, [r for r in rows if r[1] in modes[:3]])
    table("graph-growth.csv", header, rows)


if __name__ == "__main__":
    if "test" in sys.argv:
        run(0, 1, 2)
    else:
        for k in range(3):
            for a in [1, 0, 2, 4, 3, 5]:
                run(k, a)
        trace()
