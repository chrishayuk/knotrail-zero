"""Every acquisition call is a fresh executable with only a graph and no teacher."""

from data import w, sha, evidence, put, snapshot
import subprocess
import shutil
import time
import resource
import sys
import gzip
import tempfile
import os
from pathlib import Path

ARMS = "A P B C D S random single optim ungated safe".split()


def parse(lines):
    snapshots = []
    current = {}
    for line in lines.splitlines():
        tag, *vs = line.split()
        if tag == "offer":
            n, *val = map(int, vs)
            current = dict(
                n=n, offer=[val[i : i + 4] for i in range(0, len(val), 4)], trials=[]
            )
        elif tag == "trial":
            current["trials"].append([*map(int, vs[:-1]), vs[-1]])
        elif tag == "advance":
            current["selected"] = int(vs[1])
        elif tag == "snapshot":
            if "tick" in current or int(vs[0]) == 0:
                current = {}
            current.update(
                tick=int(vs[0]),
                pin=vs[1],
                digest=vs[2],
                loss=int(vs[3]),
                share=int(vs[4]),
                hits=int(vs[5]),
                pool=int(vs[6]),
                terms=[],
            )
            snapshots.append(current)
        elif tag == "term":
            current["terms"].append(list(map(int, vs)))
        else:
            raise AssertionError(line)
    return snapshots


def tool(folder, *args):
    t = time.monotonic()
    with tempfile.TemporaryFile() as f:
        p = subprocess.Popen(["./learn", *map(str, args)], cwd=folder, stdout=f)
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        if p.returncode:
            raise RuntimeError((args, p.returncode))
        f.seek(0)
        return f.read().decode(), [
            round(usage.ru_utime + usage.ru_stime, 6),
            usage.ru_maxrss,
            round(time.monotonic() - t, 6),
        ]


def prepare(folder, raw, mode):
    shutil.copyfile(w / "learn", folder / "learn")
    (folder / "learn").chmod(0o700)
    (folder / "input").write_bytes(raw)
    _, build = tool(folder, "vi-init", "state", mode, "input")
    (folder / "input").unlink()
    text, load = tool(folder, "vi-show", "state")
    return parse(text)[0], [build, load]


def fit(k, mode, n, steps, force=False):
    dest = snapshot(k, mode, n)
    cost = w / (dest.stem + ".cost")
    if not force and dest.exists() and cost.exists():
        return
    t = time.process_time()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    raw, meta = evidence(k, mode, n)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    meta.update(
        assembly=round(
            time.process_time()
            - t
            + after.ru_utime
            - before.ru_utime
            + after.ru_stime
            - before.ru_stime,
            6,
        ),
        input=sha(raw),
        bytes=len(raw),
    )
    with tempfile.TemporaryDirectory(dir=w) as d:
        root = Path(d)
        start, init = prepare(root, raw, mode)
        path = root / "state"
        meta.update(
            init=init,
            start=path.stat().st_size,
            start_gz=len(gzip.compress(path.read_bytes(), compresslevel=1, mtime=0)),
            cycle=[],
        )
        if mode in ("P", "source") and n >= 32 and k in (0, 6):
            (w / f"entry-{k}-{mode}.gz").write_bytes(
                gzip.compress(path.read_bytes(), mtime=0)
            )
        hist = [start]
        # Each process reopens a verified DB with no lesson files alongside it.
        for j in range(steps):
            assert set(f.name for f in root.iterdir()) == {"learn", "state"}
            text, spent = tool(root, "vi-step", "state", 1)
            state = parse(text)[0]
            prior = hist[-1]
            assert state["tick"] == j + 1
            added = 0 if state["selected"] == 99 else 8
            assert len(state["terms"]) == len(prior["terms"]) + added
            assert state["terms"][: len(prior["terms"])] == prior["terms"]
            assert state["loss"] <= prior["loss"]
            if mode == "safe":
                assert state["share"] >= prior["share"]
            meta["cycle"].append([*spent, path.stat().st_size])
            hist.append(state)
        meta["final_gz"] = len(
            gzip.compress(path.read_bytes(), compresslevel=1, mtime=0)
        )
        # Working checkpoints keep all private alternatives for later probes.
        cache = w / f"{k}-{mode}-{n}.db"
        path.replace(cache)
        put(dest, hist)
        if not force or not cost.exists():
            put(cost, meta)
        print(
            k,
            mode,
            n,
            "accepted",
            sum(s["selected"] != 99 for s in hist[1:]),
            "terms",
            len(hist[-1]["terms"]),
            "CPU",
            round(sum(r[0] for r in meta["cycle"]), 3),
            flush=True,
        )


def main():
    for k in range(12):
        if "donors" in sys.argv:
            fit(k, "source", 36, 6)
        if "full" in sys.argv:
            for arm in ARMS:
                fit(k, arm, 32, 10)
        if "cuts" in sys.argv:
            for n in (4, 12):
                for arm in ("A", "P", "B", "C", "D", "S"):
                    fit(k, arm, n, 2)


if __name__ == "__main__":
    main()
