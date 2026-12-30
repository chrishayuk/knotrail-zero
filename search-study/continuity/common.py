from pathlib import Path
import sys
import os
import gzip
import subprocess
import csv
import io

root = Path("search-study/continuity")
out = root / "results"
use = root.parent / "use"
lab = Path("work/continuity")
os.environ["USE_WORK"] = str(lab)
sys.path.insert(0, str(use))
from match import openings as old_panels  # noqa: E402,F401


def store(name, data):
    if isinstance(data, str):
        data = data.encode()
    if (out / name).exists():
        assert (out / name).read_bytes() == data, name
    else:
        (out / name).write_bytes(data)


def table(name, cols, rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(cols.split())
    w.writerows(rows)
    store(name, f.getvalue())


def read(file):
    return gzip.decompress(file.read_bytes()).decode().splitlines()


def run(mode, k, raw=b""):
    return subprocess.check_output([lab / "next", mode, str(k)], input=raw)


def cached(name, mode, k, raw=b""):
    if not (out / name).exists():
        assert "run" in sys.argv
        store(name, gzip.compress(run(mode, k, raw), mtime=0))
    return read(out / name)
