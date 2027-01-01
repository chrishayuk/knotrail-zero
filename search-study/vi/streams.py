"""Generate only autonomous teaching records. No engine or assessment dependency."""

from pathlib import Path
import subprocess
import shutil
import json
import gzip
import resource
import hashlib
import time

p = Path("search-study/vi")
out = p / "results"
w = Path("work/vi")


def usage():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime, r.ru_maxrss


def generate():
    root = w / "teacher"
    root.mkdir(exist_ok=True)
    for f in Path("work/consume/port").glob("*.rs"):
        shutil.copyfile(f, root / f.name)
    f = root / "channels.rs"
    text = f.read_text()
    for old, new in [
        ("games: 128,", "games: if k<12{48}else{64},"),
        ("sims: 512,", "sims: if k<12{128}else if k<18{1024}else{512},"),
        ("784006 + k as u64", "61002001 + k as u64"),
    ]:
        assert text.count(old) == 1
        text = text.replace(old, new)
    f.write_text(text)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-Ccodegen-units=1",
            "main.rs",
            "-o",
            "teacher",
        ],
        cwd=root,
        check=True,
    )
    for j in [*range(12), *range(18, 24), *range(12, 18)]:
        arm = "past" if j < 12 else "later"
        k = j % 12
        m = 128 if j < 12 else 1024 if j < 18 else 512
        dst = out / f"{arm}-{k}.gz"
        profile = w / f"{arm}-{k}.json"
        if dst.exists() and profile.exists():
            continue
        before = usage()[0]
        start = time.monotonic()
        raw = subprocess.check_output([root / "teacher", "teacher", str(j)])
        cpu, rss = usage()
        rows = [list(map(int, r.split())) for r in raw.splitlines()]
        assert set(r[0] for r in rows) == set(range(48 if j < 12 else 64))
        assert all(len(r) >= 8 and sum(r[5::2]) == m - 1 for r in rows if len(r) >= 8)
        data = gzip.compress(raw, mtime=0)
        if dst.exists():
            assert gzip.decompress(dst.read_bytes()) == raw
        else:
            dst.write_bytes(data)
        record = dict(
            stream=arm,
            history=k,
            seed=61002001 + j,
            positions=len(rows),
            budget=m,
            cpu=round(cpu - before, 4),
            peak_bytes=rss,
            elapsed=round(time.monotonic() - start, 3),
            sha=hashlib.sha256(data).hexdigest(),
        )
        profile.write_text(json.dumps(record) + "\n")
        print(record, flush=True)


if __name__ == "__main__":
    generate()
