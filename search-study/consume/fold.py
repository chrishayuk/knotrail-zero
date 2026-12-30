"""Merge the contribution of term 1044 into its input on a disposable private branch."""

from shared_v import work, res, store, table
from simplify import analyze
from train import call, pack
from external import position
from fast import export, call as actions
import tempfile
import gzip
import shutil
import json
from pathlib import Path
import numpy as np


def main():
    r = next(row for row in analyze(1) if row[1] == 1044)
    assert r[8:11] == [1024, 2, 1]
    rows = []
    log = []
    with tempfile.TemporaryDirectory(dir=work) as base:
        db = Path(base) / "tmp"
        source = work / "learning-1.sqlite"
        shutil.copyfile(source, db)
        text = call("use-fold", db)
        log.append(text)
        assert text.split()[0] in (res / "learning-1.txt").read_text()
        orig = json.loads((res / "learning-1.json").read_text())["promote"]

        def read(arm):
            return [
                list(map(int, r.split()))
                for r in call("use-show", db, arm).splitlines()
            ]

        assert orig == read("promote")
        folded = read("folded")
        assert all(
            a == b or (a[0] in (1024, 1044) and a[:-1] == b[:-1])
            for a, b in zip(orig, folded, strict=True)
        )
        assert all(t[4] != 1044 for t in orig)
        compact = [r[:] for r in folded if r[0] != 1044]
        idx = {t[0]: j for j, t in enumerate(compact)}
        for term in compact:
            if term[3] >= 0:
                term[3] = idx[term[4]]
        export(1, {"full": orig, "short": compact}, "fold", [(5, "full"), (5, "short")])
        src = Path(base) / "input"
        dst = Path(base) / "out"
        for tag in ("random", "shift"):
            for j in range(16):
                lines = []
                xy = []
                sizes = []
                for rec in gzip.open(res / f"single-{tag}-{j}.gz", "rt"):
                    path, data = rec.split(" ", 1)
                    a, b = position(path)
                    xy.append((a, b))
                    ms = sorted(map(int, data.split("|")[0].split()[::2]))
                    sizes.append(len(ms))
                    lines.append(
                        (f"0 0 {a} {b} " + " ".join(f"{m} 0" for m in ms)).encode()
                    )
                src.write_bytes(pack(1, lines))
                call("use-test", db, "promote", src, dst, "trace")
                raw = dst.read_bytes()
                call("use-test", db, "folded", src, dst, "trace")
                assert dst.read_bytes() == raw
                m = sum(sizes)
                z = np.frombuffer(raw, "<i4", m)
                trace = np.frombuffer(
                    raw, "u1", offset=4 * m + 24 * len(sizes)
                ).reshape(len(orig), m)
                lookup = {t[0]: vec for t, vec in zip(orig, trace)}
                assert np.array_equal(lookup[1044], 2 * lookup[1024])
                external = np.concatenate(
                    [
                        np.array(list(map(int, t.split())), dtype=object).reshape(
                            2, n + 1
                        )[:, 1:]
                        for t, n in zip(
                            actions(1, "details", xy, "fold"), sizes, strict=True
                        )
                    ],
                    axis=1,
                ).astype(int)
                assert np.array_equal(z, external[0]) and np.array_equal(z, external[1])
                rows.append([tag, j, len(xy), m, int((lookup[1044] > 0).sum())])
            print("folded", tag, flush=True)
        for arm in ("promote", "folded"):
            log.append(call("use-step", db, arm, 3))
        assert [r.split()[0:1] + r.split()[2:5] for r in log[1].splitlines()] == [
            r.split()[0:1] + r.split()[2:5] for r in log[2].splitlines()
        ]
        assert read("promote")[len(orig) :] == read("folded")[len(orig) :]
        log.append(json.dumps(read("folded")[len(orig) :]) + "\n")
    table("fold.csv", "family part positions scores active", rows)
    store("fold.txt", "".join(log))


if __name__ == "__main__":
    main()
