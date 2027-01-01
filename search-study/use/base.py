import os
from pathlib import Path
import sys
import io
import csv
import gzip
import subprocess

root = Path("search-study/use")
out = root / "results"
lab = Path(os.environ.get("USE_WORK", "work/use"))
sys.path.insert(0, "search-study/persist")
import util as util  # noqa: E402


def store(file, data):
    p = out / file
    if isinstance(data, str):
        data = data.encode()
    if p.exists():
        assert p.read_bytes() == data, p
    else:
        p.write_bytes(data)


def table(name, keys, rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(keys.split())
    w.writerows(rows)
    store(name, f.getvalue())


def execute(name, mode, i, stdin=b""):
    p = out / name
    if not p.exists():
        assert "run" in sys.argv
        raw = subprocess.check_output([lab / "port/play", mode, str(i)], input=stdin)
        store(name, gzip.compress(raw, mtime=0))
    return gzip.decompress(p.read_bytes()).decode().splitlines()
