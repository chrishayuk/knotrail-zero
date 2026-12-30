"""Files for the consolidation experiments. Earlier studies are read-only."""

from pathlib import Path
import sys
import gzip
import csv
import io

here = Path("search-study/intuition")
out = here / "results"
sys.path.insert(0, str(here.parent / "value"))
import ledger as value  # noqa: E402,F401

sys.path.insert(0, str(here))


def save(file, data):
    if isinstance(data, str):
        data = data.encode()
    p = out / file
    if p.exists():
        assert p.read_bytes() == data, file
    else:
        p.write_bytes(data)


def table(file, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(file, buf.getvalue())


def read(file):
    return gzip.decompress((out / file).read_bytes()).decode().splitlines()
