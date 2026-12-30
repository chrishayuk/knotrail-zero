"""Check secondary score contribution under whole-game competition."""

from replicate_eval import (
    starts,
    res,
    store,
    digest,
    models,
    state,
    replay,
    check,
    call,
    table,
    interval,
)
from shared_v import work
import numpy as np
import gzip
import sys
import json
import time


def prepare():
    for f, h in json.loads((res / "induced-lock.json").read_text()).items():
        assert digest(res / f) == h
    for k in range(3):
        models(k)
        sections = []
        lines = iter((work / f"replicate-{k}.txt").read_text().splitlines(True))
        head = [next(lines) for _ in range(8)]
        for line in lines:
            sections.append([line] + [next(lines) for _ in range(int(line.split()[1]))])
        assert len(sections) == 10
        (work / f"final-{k}.txt").write_text(
            "".join(head + sum((s for i, s in enumerate(sections) if i % 5 != 4), []))
        )
    print("locked", flush=True)
    assert len(starts("final-starts.txt", 32, 991140, 993001)) == 8192


def run(worker):
    while not (res / "final-starts.txt").exists():
        time.sleep(1)
    paths = [
        bytes.fromhex(p) for p in (res / "final-starts.txt").read_text().splitlines()
    ]
    for j in range(worker, 128, 2):
        for k in range(3):
            name = f"final-{j}-{k}.gz"
            if not (res / name).exists():
                q = [
                    (*state(replay(8, paths[i])[0], 1), s, 1023100 + 2 * i + s, 100)
                    for i in range(64 * j, 64 * j + 64)
                    for s in (0, 1)
                ]
                out = call(k, "match", q, "final")
                assert len(out) == 128
                store(name, gzip.compress(("\n".join(out) + "\n").encode(), mtime=0))
            scores = []
            for t, row in zip(range(128), gzip.open(res / name, "rt"), strict=True):
                p = paths[j * 64 + t // 2].hex()
                results = {q: check(p + q, t % 2, None) for q in set(row.split())}
                assert len(row.split()) == 8
                scores.extend(results[q] for q in row.split())
            store(f"points-{j}-{k}.bin", bytes(scores))
        print("panel", j, flush=True)


def report():
    panels = []
    for j in range(32):
        files = [
            res / f"points-{j * 4 + t}-{k}.bin" for t in range(4) for k in range(3)
        ]
        if not all(f.exists() for f in files):
            break
        x = np.array([np.frombuffer(f.read_bytes(), np.uint8) for f in files])
        assert x.max() <= 2
        panels.append(
            x.reshape(4, 3, 64, 2, 2, 4)
            .mean(3)
            .transpose(0, 2, 3, 1, 4)
            .reshape(256, 6, 4)
            / 2.0
        )
    assert len(panels) == 32 or "partial" in sys.argv
    a = np.concatenate(panels)
    rows = []
    names = ["stalled", "atomic", "library", "muted"]
    for label, p in [("combined", a), ("first", a[:, :3]), ("new", a[:, 3:])]:
        for family, z in [
            ("all", p),
            ("random", p[np.arange(len(p)) // 256 % 2 == 0]),
            ("uct", p[np.arange(len(p)) // 256 % 2 == 1]),
        ]:
            for i, arm in enumerate(names):
                for j, ref in enumerate(names):
                    u = z[:, :, i]
                    v = z[:, :, j]
                    rows.append(
                        [
                            label,
                            family,
                            arm,
                            ref,
                            len(u),
                            *interval(u.mean(1)),
                            *interval((u - v).mean(1)),
                            " ".join(str(t) for t in (u - v).mean(0)),
                        ]
                    )
    table(
        "final.csv" if len(panels) == 32 else "partial.csv",
        "group family arm ref starts score low high delta lower upper fits",
        rows,
    )


if __name__ == "__main__":
    if "prepare" in sys.argv:
        prepare()
    for i in range(2):
        if str(i) in sys.argv:
            run(i)
    if "report" in sys.argv:
        report()
