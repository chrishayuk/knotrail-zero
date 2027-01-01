"""Compute exposure-corrected preferences on fixed trajectories external to fitting."""

import csv
import gzip
import io
import json
import subprocess
import sys

import numpy as np
from compare import player, seeds, folder, write, table, check


def unpack(a):
    return np.unpackbits(
        a.astype("<u8").reshape(-1, 1).view("u1"), axis=1, bitorder="little"
    ).astype(bool)


def ratio(n, d):
    return np.divide(n, d, out=np.zeros_like(n, dtype=float), where=d > 0)


def main():
    rows = []
    refs = None
    data = []
    selected = {}
    if (folder / "lock.csv").exists():
        for r in csv.DictReader((folder / "lock.csv").open()):
            if r["method"] == "learned":
                selected[int(r["seed"]), int(r["generation"])] = int(r["id"])
    for seed in seeds:
        path = folder / str(seed) / "top.gz"
        if "run" in sys.argv:
            raw = subprocess.check_output([player, "probe", str(seed)])
            if path.exists():
                assert gzip.decompress(path.read_bytes()) == raw
            else:
                write(path, gzip.compress(raw, mtime=0))
        raw = gzip.decompress(path.read_bytes()).splitlines()
        logs = [x for x in raw if x.startswith(b"path")]
        obs = np.loadtxt(
            io.BytesIO(b"\n".join(x for x in raw if not x.startswith(b"path"))),
            dtype=np.uint64,
        )
        if refs is None:
            refs = obs[:, :5]
            paths = logs
            assert len(logs) == 512
            for i, line in enumerate(logs):
                assert int(line.split()[1]) == i
                check(line.split()[2].decode(), 0, None)
        else:
            assert np.array_equal(refs, obs[:, :5]) and paths == logs
        legal = unpack(obs[:, 4])
        assert legal.sum(axis=1).min() >= 2
        offered = legal.sum(axis=0)
        uniform = legal / legal.sum(axis=1, keepdims=True)
        base = ratio(uniform.sum(axis=0), offered)
        corners = [0, 7, 56, 63]
        n = legal[:, corners].sum(axis=1)
        sample = (n > 0) & (n < legal.sum(axis=1))
        weights = []
        terms = [0]
        for row in csv.DictReader((folder / str(seed) / "trace.csv").open()):
            if row["arm"] != "0":
                terms.append(int(row["terms"]))
        for i in range(13):
            top = unpack(obs[:, 4 + i])
            assert not (top & ~legal).any() and top.any(axis=1).all()
            w = top / top.sum(axis=1, keepdims=True)
            weights.append(w[:, corners].sum(axis=1)[sample])
            delta = 100 * (ratio(w.sum(axis=0), offered) - base)
            data.append([seed, i, terms[i], np.round(delta, 5).tolist()])
        for g in range(1, 5):
            parent = 3 * g - 5 if g > 1 else 0
            for method, idx in [
                ("default", 3 * g - 2),
                ("learned", selected.get((seed, g))),
            ]:
                if idx is None:
                    continue
                a, b = weights[parent], weights[idx]
                rows.append(
                    [
                        seed,
                        g,
                        method,
                        idx,
                        len(a),
                        round(100 * a.mean(), 5),
                        round(100 * b.mean(), 5),
                        round(100 * np.maximum(0, b - a).mean(), 5),
                        round(100 * np.maximum(0, a - b).mean(), 5),
                    ]
                )
    table(
        "preference.csv",
        "seed generation method id offers previous now gained lost",
        rows,
    )
    obj = dict(
        n=len(refs),
        exposure=offered.tolist(),
        base=np.round(base * 100, 5).tolist(),
        rows=data,
        lock={str(s): [0] + [selected[s, g] for g in range(1, 5)] for s in seeds[3:]},
    )
    write(folder / "map.json", (json.dumps(obj, separators=(",", ":")) + "\n").encode())
    template = folder.parent / "heatmap.html.in"
    write(
        folder.parent / "heatmap.html",
        template.read_text()
        .replace("/*payload*/", json.dumps(obj, separators=(",", ":")))
        .encode(),
    )


if __name__ == "__main__":
    main()
