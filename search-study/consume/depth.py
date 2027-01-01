"""Does longer training just improve all the controls equally?"""

from shared_v import digest, interval, work, store, table, res
from train import call
from restart import terms, refresh
from matches import replay, state, check
from fast import export, call as play
from functional import positions
from pathlib import Path
from catalog import setup
import shutil
import numpy as np
import gzip
import tempfile
import json
import sys
import subprocess

labels = ["ordinary", "repeat", "mute", "swap-repeat", "swap-old", "acquired"]


def acquire(k):
    path = res / f"depth-{k}.json"
    if path.exists():
        return
    log = []
    with tempfile.TemporaryDirectory(dir=work) as temp:
        db = Path(temp) / "research"
        new = Path(temp) / "new"
        full = {}
        new.write_bytes(refresh(k))
        shutil.copyfile(work / f"learning-{k}.sqlite", db)
        original = json.loads((res / f"learning-{k}.json").read_text())
        for arm in labels[:2]:
            assert terms(db, arm) == original[arm]
            log.extend(
                [
                    call("use-step", db, arm, 6),
                    call("use-refresh", db, arm, new),
                    call("use-step", db, arm, 6),
                ]
            )
            full[arm] = terms(db, arm)
            print(k, arm, len(full[arm]), flush=True)
        full["acquired"] = json.loads((res / f"course-{k}.json").read_text())["full192"]
        assert (
            full["acquired"]
            == json.loads((res / f"resumed-{k}.json").read_text())["later"]
        )
        store(f"depth-{k}.txt", "".join(log))
        store(path.name, json.dumps(full, sort_keys=True) + "\n")


def install(k):
    pin = json.loads((res / "depth-lock.json").read_text())
    for name, h in pin.items():
        assert digest(res / name) == h
    setup(k)
    models = json.loads((res / f"depth-{k}.json").read_text())
    for x in labels[2:-1]:
        models[x] = models["acquired"]
    export(k, models, "depth", list(zip([1, 2, 8, 2, 3, 67], labels, strict=True)))


def games(k):
    paths = positions(course=True)
    data = []
    for j in range(32):
        if j % 4 >= 2:
            continue
        file = f"depth-{k}-{j}.gz"
        if not (res / file).exists():
            assert "play" in sys.argv
            req = [
                (*state(replay(8, paths[i])[0], 1), seat, 883000 + 2 * i + seat, 100)
                for i in range(j * 64, j * 64 + 64)
                for seat in (0, 1)
            ]
            g = play(k, "match", req, "depth")
            assert len(g) == 128
            store(file, gzip.compress(("\n".join(g) + "\n").encode(), mtime=0))
        for t, (line, previous) in enumerate(
            zip(
                gzip.open(res / file, "rt"),
                gzip.open(res / f"lesson-{k}-{j}.gz", "rt"),
                strict=True,
            )
        ):
            assert line.split()[-1] == previous.split()[6]
            path = paths[64 * j + t // 2]
            data.append(
                [check(path.hex() + end, t % 2, None) / 2 for end in line.split()]
            )
        print("depth", k, j, flush=True)
    return np.array(data).reshape(1024, 2, len(labels)).mean(1)


def force(k):
    from external import position

    roots = [position(r.split()[0]) for r in gzip.open(res / "course-end.gz", "rt")]
    out = subprocess.check_output(
        [work / "player/verify", str(k), "depth"],
        input="".join(f"{a} {b}\n" for a, b in roots).encode(),
    )
    store(f"depth-end-{k}.gz", gzip.compress(out, mtime=0))
    z = []
    for r, t in zip(
        out.decode().splitlines(),
        gzip.open(res / f"course-end-{k}.gz", "rt"),
        strict=True,
    ):
        oracle, y = r.split("|")
        prev, q = t.split("|")
        assert oracle == prev and y.split()[-2:] == q.split()[12:14]
        z.append([int(i) == 1 for i in y.split()[1::2]])
    return np.array(z, dtype=int)


def assess():
    g = []
    w = []
    for k in range(3):
        install(k)
        g.append(games(k))
        w.append(force(k))
    out = []
    for group, data in [("uct100", g), ("every_defence", w)]:
        a = np.stack(data)
        for i, n in enumerate(labels):
            for j, b in enumerate(labels):
                x = a[:, :, i]
                y = a[:, :, j]
                out.append(
                    [
                        group,
                        n,
                        b,
                        x.shape[1],
                        (x > y).sum(),
                        (x < y).sum(),
                        *interval(x.mean(0)),
                        *interval((x - y).mean(0)),
                        *(x - y).mean(1),
                    ]
                )
    table(
        "depth.csv",
        "population arm ref roots better worse score low high delta lower upper h0 h1 h2",
        out,
    )


if __name__ == "__main__":
    if "fit" in sys.argv:
        for k in range(3):
            acquire(k)
        store(
            "depth-lock.json",
            json.dumps(
                {p.name: digest(p) for p in res.glob("depth-[0-2].*")}, sort_keys=True
            )
            + "\n",
        )
    else:
        assess()
