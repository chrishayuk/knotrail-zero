"""Immutable evidence for the offline ADDRESS experiment."""

from pathlib import Path
import gzip
import sys
import io
import csv
import subprocess

here = Path("search-study/address")
out = here / "results"
lab = Path("work/address")
judgement = here.parent / "judgement"
sys.path.insert(0, str(judgement))
import journal as prior  # noqa: E402

prior.work = lab


def save(name, content):
    if isinstance(content, str):
        content = content.encode()
    if (out / name).exists():
        assert (out / name).read_bytes() == content, name
    else:
        (out / name).write_bytes(content)


def table(name, header, rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(name, f.getvalue())


def load(name):
    return gzip.decompress((out / name).read_bytes()).decode().splitlines()


def call(cmd, data):
    return subprocess.check_output([lab / "direct", cmd, "0"], input=data)
