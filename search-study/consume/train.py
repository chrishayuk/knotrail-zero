"""Drive proposals from saved Knotrail inputs only. No exam or solver access."""

from shared_v import prev, res, work, study, store
from lessons import rows
from mine import direction, offsets, codebook
from transfer import bit
import struct
import subprocess
import sys
import json
import gzip
import shutil
import time
import resource
import tempfile
import numpy as np

arms = ("ordinary", "repeat", "review", "witness", "promote", "sham")


def parameters():
    rel = json.loads((study.parent / "iv/results/layers.json").read_text())[2]
    source, rules = codebook(rel)
    model = json.loads((study.parent / "persist/results/learner-2.json").read_text())[
        "2048"
    ]["links"]
    data = struct.pack("<Q", source)
    for group in rules:
        data += bytes([len(group)]) + b"".join(
            struct.pack("<Qb", gate, d) for gate, d in group
        )
    data += bytes([len(model), len(offsets)]) + b"".join(
        struct.pack("bb", *v) for v in offsets
    )
    data += b"".join(bytes(row[2:]) for row in model)
    data += b"".join(
        struct.pack(
            "<Q", bit(i for i in range(64) if i != a and direction(a, i) == (y, x))
        )
        for a in range(64)
        for y, x, *_ in model
    )
    return data


def section(x):
    return struct.pack("<I", len(x)) + x


def pack(k, lines):
    # Encode the frozen parent only. Discard the port's independent mark field.
    enc = subprocess.check_output(
        ["work/use/port/play", "encode", str(k % 3)], input=b"\n".join(lines) + b"\n"
    ).splitlines()
    boards = []
    sizes = []
    moves = []
    scores = []
    targets = []
    for line, r in zip(lines, enc, strict=True):
        game, _, a, b, *mc = map(int, line.split())
        mv = mc[::2]
        v = [float(x) for x in r.split()[1:]]
        assert len(v) == len(mv)
        sizes.append(len(mv))
        moves += mv
        boards.append((a, b))
        scores += v
        targets += mc[1::2]
    x, y = np.array(boards, "<u8").T
    return b"".join(
        map(
            section,
            [
                x.tobytes(),
                y.tobytes(),
                bytes(moves),
                bytes(sizes),
                np.rint(np.array(scores) * 1e6).astype("<i4").tobytes(),
                np.array(targets, "<i4").tobytes(),
            ],
        )
    )


def inputs(k):
    cases = sorted(rows(k), key=lambda line: int(line.split()[0]))
    bound = sum(int(r.split()[0]) < 96 for r in cases)
    return pack(k, cases) + section(parameters()) + section(struct.pack("<I", bound))


def call(*args):
    return subprocess.check_output([work / "learn", *map(str, args)], text=True)


def cpu():
    a = resource.getrusage(resource.RUSAGE_CHILDREN)
    return a.ru_utime + a.ru_stime


def run(k):
    name = f"learning-{k}"
    if (res / (name + ".json")).exists():
        return
    with tempfile.TemporaryDirectory(dir=work) as temp:
        d = __import__("pathlib").Path(temp)
        db = d / "state"
        db.write_bytes(
            gzip.decompress((prev / f"review-{k % 3}-chain.sqlite.gz").read_bytes())
        )
        f = d / "inputs"
        f.write_bytes(inputs(k))
        call("use-init", db, f)
        f.unlink()
        log = ""
        summary = {}
        cost = {}
        # Close the process and copy a complete mid-curriculum repository.
        mid = d / "mid"
        for arm in arms:
            start = cpu()
            t = time.monotonic()
            prefix = call("use-step", db, arm, 3)
            if arm == "promote":
                shutil.copyfile(db, mid)
            suffix = call("use-step", db, arm, 3)
            log += prefix + suffix
            desc = call("use-show", db, arm)
            summary[arm] = [list(map(int, x.split())) for x in desc.splitlines()]
            cost[arm] = [round(cpu() - start, 3), round(time.monotonic() - t, 3)]
            if arm == "promote":
                assert call("use-step", mid, arm, 3) == suffix
                assert call("use-show", mid, arm) == desc
            print(
                k,
                arm,
                len(summary[arm]),
                cost[arm],
                suffix.splitlines()[-1][:43],
                flush=True,
            )
        # Preserve full archives in scratch and commit one portable example.
        shutil.copyfile(db, work / f"{name}.sqlite")
        if k == 0:
            store(
                name + ".sqlite.gz",
                gzip.compress(db.read_bytes(), compresslevel=3, mtime=0),
            )
        store(name + ".txt", log)
        store(name + ".json", json.dumps(summary, sort_keys=True) + "\n")
        store(name + "-time.json", json.dumps(cost, sort_keys=True) + "\n")


if __name__ == "__main__":
    for s in sys.argv[1:]:
        run(int(s))
