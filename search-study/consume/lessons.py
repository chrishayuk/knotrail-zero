"""Make autonomous policy evidence using the original teacher with fresh streams."""

from shared_v import store, res, work, study, table
import gzip
import subprocess
import shutil


def build():
    src = work / "port"
    src.mkdir(exist_ok=True)
    for p in (work.parent / "use/port").glob("*.rs"):
        shutil.copyfile(p, src / p.name)
    p = src / "channels.rs"
    text = p.read_text()
    assert text.count("676101 + k as u64") == 1
    p.write_text(text.replace("676101 + k as u64", "784006 + k as u64"))
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "main.rs",
            "-o",
            "play",
        ],
        cwd=src,
        check=True,
    )


def path(k):
    if k < 3:
        return res / f"train-{k}.gz"
    return study.parent / f"use/results/train-{k - 3}.gz"


def rows(k):
    return [
        line
        for line in gzip.decompress(path(k).read_bytes()).splitlines()
        if len(line.split()) >= 8
    ]


if __name__ == "__main__":
    build()
    stats = []
    for k in range(6):
        if not path(k).exists():
            payload = subprocess.check_output([work / "port/play", "teacher", str(k)])
            store(path(k).name, gzip.compress(payload, mtime=0))
        records = [list(map(int, row.split())) for row in rows(k)]
        assert {r[0] for r in records} == set(range(128))
        assert all(sum(r[5::2]) == 511 for r in records)
        stats.append(
            [
                k,
                len(records),
                sum(r[0] < 96 for r in records),
                sum(len(r[4::2]) for r in records),
            ]
        )
        print(stats[-1], flush=True)
    table("teaching.csv", "stream positions discovery moves", stats)
