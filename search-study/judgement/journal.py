"""Immutable, local transcripts. Only the rollout generator supplies training evidence."""

from pathlib import Path
import io
import csv
import gzip
import subprocess
import sys

root = Path("search-study/judgement")
out = root / "results"
work = Path("work/judgement")
prev = root.parent / "continuity"
use = root.parent / "use"
sys.path.insert(0, str(prev))


def save(name, data):
    if isinstance(data, str):
        data = data.encode()
    if (out / name).exists():
        assert (out / name).read_bytes() == data, name
    else:
        (out / name).write_bytes(data)


def table(name, header, rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(name, f.getvalue())


def lines(name):
    return gzip.decompress((out / name).read_bytes()).decode().splitlines()


def binary(mode, k, raw=b""):
    return subprocess.check_output([work / "direct", mode, str(k)], input=raw)


def cache(name, mode, k, raw=b""):
    if not (out / name).exists():
        assert "run" in sys.argv
        save(name, gzip.compress(binary(mode, k, raw), mtime=0))
    return lines(name)
