"""Audit the native displacement learning branches and export the learned programs."""

from shared_v import res, work, store, table, digest
from rebuild import arms
from fast import export, call
from train import call as graph, pack, section, rows
from coverage_v import grouped, bit
from parity import reference
from external import position
import gzip
import subprocess
import json
import tempfile
from pathlib import Path
import numpy as np

layout = [
    (60, "plain"),
    (61, "site"),
    (62, "link"),
    (63, "chain"),
    (63, "chain-reuse"),
    (63, "chain-sham"),
    (64, "once"),
    (65, "blind"),
    (66, "skip305"),
    (67, "no-seed"),
    (3, "remove"),
    (2, "simple"),
    (4, "legacy"),
    (3, "old"),
    (2, "repeat"),
    (4, "witness"),
    (1, "ordinary"),
]


def check():
    for name, pin in json.loads((res / "survey-lock.json").read_text()).items():
        assert digest(res / name) == pin


def setup(k):
    text = (res / f"survey-{k}.txt").read_text().splitlines()
    tables = []
    for arm in arms[:4]:
        a = [line.split()[2:] for line in text if line.startswith("row " + arm + " ")]
        tables.append(str(len(a)) + "\n" + "".join(" ".join(z) + "\n" for z in a))
    (work / f"catalog-{k}.txt").write_text("".join(tables))
    models = {
        name: json.loads((res / f"survey-{k}-{name}.json").read_text()) for name in arms
    }
    models.update({name: models["chain"] for _, name in layout[6:13]})
    original = json.loads((res / f"learning-{k}.json").read_text())
    models.update(
        old=original["review"],
        repeat=original["repeat"],
        witness=original["witness"],
        ordinary=original["ordinary"],
    )
    export(k, models, "library", layout)
    return models


def execute(k, data, m, keys):
    with tempfile.TemporaryDirectory(dir=work) as d:
        p = Path(d) / "data"
        out = Path(d) / "decisions"
        p.write_bytes(data)
        values = {}
        for key in keys:
            graph(
                "use-test",
                work / f"survey-{k}.sqlite",
                "learned-" + key,
                p,
                out,
                "induced",
            )
            raw = out.read_bytes()
            values[key] = (
                np.frombuffer(raw, "<i4", m),
                np.frombuffer(raw, "<u8", offset=4 * m),
            )
        return values


def agreement(k):
    setup(k)
    cases = rows(k)[::23]
    xy = [tuple(map(int, line.split()[2:4])) for line in cases]
    sizes = [(len(line.split()) - 4) // 2 for line in cases]
    m = sum(sizes)
    values = execute(k, pack(k, cases), m, arms)
    data = [
        np.array(list(map(int, line.split())), dtype=object).reshape(
            len(layout), size + 1
        )
        for line, size in zip(call(k, "details", xy, "library"), sizes, strict=True)
    ]
    for i, a in enumerate(arms):
        assert np.array_equal(values[a][0], np.concatenate([x[i, 1:] for x in data]))
        assert np.array_equal(values[a][1], np.array([x[i, 0] for x in data]))
    return [k, len(cases), m, len(arms) * m]


def examination():
    target = work / "player"
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "codegen-units=1",
            "-O",
            "permanence.rs",
            "-o",
            "exhaust",
        ],
        cwd=target,
        check=True,
    )
    for label, data in grouped():
        xy = [
            tuple(bit(i for i, x in b.items() if x == s) for s in (1, -1))
            for b, _, _ in data
        ]
        truth = [t for b, t, _ in data]
        yield label, xy, truth
    for family in ("random", "shift"):
        xy = []
        for i in range(16):
            xy.extend(
                position(line.split()[0])
                for line in gzip.open(res / f"single-{family}-{i}.gz", "rt")
            )
        yield "ext-" + family, xy, None


def verify():
    check()
    table(
        "survey-parity.csv", "k boards actions scores", [agreement(k) for k in range(3)]
    )
    import shutil

    shutil.copyfile("search-study/consume/permanence.rs", work / "player/permanence.rs")
    out = []
    for label, xy, t in examination():
        a, b = np.array(xy, "<u8").T
        n = len(a)
        inp = "".join(f"{x} {y}\n" for x, y in xy)
        records = subprocess.check_output(
            [work / "player/exhaust"], input=inp, text=True
        )
        truth = [int(line.split()[0]) for line in records.splitlines()]
        assert n == len(truth)
        if t is not None:
            # Historical sources encode absolute colours. Only assert exhaustive
            # parity where black is to play, corrected below by respective side.
            if label.startswith(("stress", "challenge")):
                from shared_v import prev, load

                order = load(prev / (label + ".gz"))
                alt = [position(r[0]) for r in order]
                ans = subprocess.check_output(
                    [work / "player/exhaust"],
                    input="".join(f"{x} {y}\n" for x, y in alt),
                    text=True,
                )
                assert [int(line.split()[0]) for line in ans.splitlines()] == t
            truth = t
        else:
            store(label + ".gz", gzip.compress(records.encode(), mtime=0))
        data = b"".join(
            map(
                section,
                [
                    a.tobytes(),
                    b.tobytes(),
                    bytes(n),
                    b"\1" * n,
                    bytes(4 * n),
                    bytes(4 * n),
                ],
            )
        )
        historical = list(reference(xy))
        for k in range(3):
            z = execute(k, data, n, arms[:4])
            masks = {key: r[1].tolist() for key, r in z.items()}
            masks["earlier"] = historical
            for key, mask in masks.items():
                out.append(
                    [
                        label,
                        k,
                        key,
                        n,
                        sum(v.bit_count() for v in truth),
                        sum((v & t).bit_count() for v, t in zip(mask, truth)),
                        sum((v & ~t).bit_count() for v, t in zip(mask, truth)),
                        sum((v & ~h).bit_count() for v, h in zip(mask, historical)),
                        sum((h & ~v).bit_count() for v, h in zip(mask, historical)),
                    ]
                )
        print(label, out[-2], flush=True)
    table(
        "new-coverage.csv",
        "panel history program boards permanent claims false positives_vs_earlier omissions_vs_earlier",
        out,
    )


if __name__ == "__main__":
    verify()
