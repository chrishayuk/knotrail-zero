"""Dedicated output. Earlier studies remain read-only."""

from pathlib import Path
import sys
import gzip
import csv
import io

here = Path("search-study/value")
out = here / "results"
sys.path.insert(0, str(here.parent / "inquiry"))
import evidence as previous  # noqa: E402
import queries  # noqa: E402,F401

archive = previous.archive


def save(name, raw):
    if isinstance(raw, str):
        raw = raw.encode()
    path = out / name
    if path.exists():
        assert path.read_bytes() == raw, name
    else:
        path.write_bytes(raw)


def table(file, keys, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(keys.split())
    w.writerows(rows)
    save(file, buf.getvalue())


def load(name):
    return gzip.decompress((out / name).read_bytes()).decode().splitlines()


# Two legacy studies have a cross.py. Prefer the ADDRESS version.
sys.path.insert(0, str(previous.here))
sys.path.insert(0, str(here))
