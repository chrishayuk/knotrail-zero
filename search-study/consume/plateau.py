"""A graph-only continuation experiment. Resume identical stalled proposals in private."""

from shared_v import res, work, store, interval, digest, table
from pathlib import Path
from train import call
from restart import terms
from functional import positions, state, replay, check
from fast import export, call as play
from catalog import setup
from external import position
import numpy as np
import tempfile
import json
import gzip
import subprocess
import shutil
import sys
import copy

arms = ["stalled", "library", "atomic", "muted"]


def fit(k):
    if (res / f"plateau-{k}.json").exists():
        return
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        p = Path(tmp) / "start"
        branch = Path(tmp) / "offer"
        p.write_bytes(gzip.decompress((res / f"checkpoint-{k}.sqlite.gz").read_bytes()))
        log = [call("use-step", p, "main", 6)]
        before = terms(p, "main")
        assert log[0].splitlines()[-1].split()[3] == "99"
        models = {}
        for arm in arms[:3]:
            shutil.copyfile(p, branch)
            if arm != "stalled":
                log.append(call("use-menu", branch, "main", arm))
                assert before == terms(branch, "main")
            q = call("use-step", branch, "main", 6)
            if arm == "stalled":
                costs = [
                    int(s.split()[4])
                    for s in q.splitlines()
                    if s.startswith("candidate")
                ]
                assert costs == costs[:3] * 6
            log.append(q)
            models[arm] = x = terms(branch, "main")
            assert x[: len(before)] == before
            assert arm != "stalled" or x == before
            print(k, arm, len(x), sum(t[4] != 0 for t in x), flush=True)
        models["muted"] = copy.deepcopy(models["library"])
        for t in models["muted"][len(before) :]:
            if t[4] > 0:
                t[-1] = 0
        store(f"plateau-{k}.txt", "".join(log))
        store(f"plateau-{k}.json", json.dumps(models, sort_keys=True) + "\n")


def install(k):
    setup(k)
    x = json.loads((res / f"plateau-{k}.json").read_text())
    assert (
        x["stalled"] == json.loads((res / f"course-{k}.json").read_text())["offline12"]
    )
    export(k, x, "plateau", [(67, n) for n in arms])


def games(k, paths):
    data = []
    for j in range(16):
        f = f"plateau-{k}-{j}.gz"
        if not (res / f).exists():
            assert "play" in sys.argv
            req = [
                (*state(replay(8, paths[i])[0], 1), seat, 921000 + 2 * i + seat, 100)
                for i in range(64 * j, 64 * j + 64)
                for seat in (0, 1)
            ]
            out = play(k, "match", req, "plateau")
            store(f, gzip.compress(("\n".join(out) + "\n").encode(), mtime=0))
        for i, line in zip(range(128), gzip.open(res / f, "rt"), strict=True):
            path = paths[64 * j + i // 2]
            data.append([check(path.hex() + q, i % 2, None) / 2 for q in line.split()])
        print("seats", k, j, flush=True)
    return np.array(data).reshape(1024, 2, len(arms)).mean(1)


def guarantees(k):
    roots = [
        position(line.split()[0]) for line in gzip.open(res / "course-end.gz", "rt")
    ]
    out = subprocess.check_output(
        [work / "player/verify", str(k), "plateau"],
        input="".join(f"{a} {b}\n" for a, b in roots).encode(),
    )
    store(f"plateau-end-{k}.gz", gzip.compress(out, mtime=0))
    rows = []
    for line, t in zip(
        out.decode().splitlines(),
        gzip.open(res / f"course-end-{k}.gz", "rt"),
        strict=True,
    ):
        ref, a = line.split("|")
        oracle, b = t.split("|")
        assert oracle == ref and a.split()[:2] == b.split()[4:6]
        rows.append([int(z) == 1 for z in a.split()[1::2]])
    return np.array(rows, dtype=int)


def assess():
    for f, h in json.loads((res / "plateau-lock.json").read_text()).items():
        assert digest(res / f) == h
    paths = positions(ladder=True, wide=True, plateau=True)
    data = {"games": [], "guarantees": []}
    for k in range(3):
        install(k)
        data["games"].append(games(k, paths))
        data["guarantees"].append(guarantees(k))
    rows = []
    for family, trials in data.items():
        a = np.stack(trials)
        for i, arm in enumerate(arms):
            for j, base in enumerate(arms):
                u = a[:, :, i]
                v = a[:, :, j]
                rows.append(
                    [
                        family,
                        arm,
                        base,
                        u.shape[1],
                        (u > v).sum(),
                        (v > u).sum(),
                        *interval(u.mean(0)),
                        *interval((u - v).mean(0)),
                        *(u - v).mean(1),
                    ]
                )
    table(
        "plateau.csv",
        "panel arm base n gained lost score low high delta lower upper h0 h1 h2",
        rows,
    )


if __name__ == "__main__":
    if "fit" in sys.argv:
        for k in range(3):
            fit(k)
        store(
            "plateau-lock.json",
            json.dumps(
                {p.name: digest(p) for p in res.glob("plateau-?.*")}, sort_keys=True
            )
            + "\n",
        )
    else:
        assess()
