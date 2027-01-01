"""Generate fresh donor and target observations. Each job is independently resumable."""

from pathlib import Path
from run import tool
from data import w, out, sha, freeze, put, read
import sys
import shutil
import gzip
import subprocess

lab = w / "confirm"
dst = out / "confirm"
lab.mkdir(exist_ok=True)
dst.mkdir(exist_ok=True)


def build():
    root = lab / "teacher"
    root.mkdir(exist_ok=True)
    for f in Path("work/consume/port").glob("*.rs"):
        shutil.copyfile(f, root / f.name)
    f = root / "channels.rs"
    src = f.read_text()
    for a, b in [
        ("games: 128,", "games: if k<36 {48} else {64},"),
        ("sims: 512,", "sims: if k<36 {128} else if k<54 {1024} else {512},"),
        ("784006 + k as u64", "62001001 + k as u64"),
    ]:
        assert src.count(a) == 1
        src = src.replace(a, b)
    f.write_text(src)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-Ccodegen-units=1",
            "main.rs",
            "-o",
            "learn",
        ],
        cwd=root,
        check=True,
    )


def generate(k, source):
    j = k if source else k + 36
    group = "past" if source else "later"
    base = f"{group}-{k}"
    profile = lab / (base + ".json")
    f = dst / (base + ".gz")
    budget = 128 if source else 1024 if k < 18 else 512
    if f.exists() and profile.exists():
        assert read(profile)["sha"] == sha(f.read_bytes())
        return
    text, (cpu, peak, elapsed) = tool(lab / "teacher", "teacher", j)
    raw = text.encode()
    rows = [list(map(int, line.split())) for line in raw.splitlines()]
    assert set(r[0] for r in rows) == set(range(48 if source else 64))
    assert all(sum(r[5::2]) == budget - 1 for r in rows if len(r) >= 8)
    if f.exists():
        assert gzip.decompress(f.read_bytes()) == raw
    else:
        freeze(f, gzip.compress(raw, mtime=0))
    meta = dict(
        stream=group,
        history=k,
        seed=62001001 + j,
        positions=len(rows),
        budget=budget,
        cpu=cpu,
        peak_bytes=peak,
        elapsed=elapsed,
        sha=sha(f.read_bytes()),
    )
    put(profile, meta)
    print(group, k, cpu, peak, len(rows), flush=True)


if __name__ == "__main__":
    if "build" in sys.argv:
        build()
    for group in ["past", "later"]:
        if group in sys.argv:
            for k in range(36):
                generate(k, group == "past")
