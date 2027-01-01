"""Othello only. Keep all earlier studies read-only."""

import sys
from pathlib import Path
import csv
import io
import os
import hashlib
import json

here = Path("search-study/acquire")
out = here / "results"
lab = Path("work/acquire")


def previous():
    sys.path.insert(0, str(here.parent / "twin"))
    import shared

    sys.path.insert(0, str(here))
    return shared


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(name, data):
    p = out / name
    if isinstance(data, str):
        data = data.encode()
    if p.exists():
        assert p.read_bytes() == data, name
    else:
        f = p.with_suffix(".part")
        f.write_bytes(data)
        os.replace(f, p)


def table(name, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(name, buf.getvalue())


def store(name, d):
    save(name, json.dumps(d, sort_keys=True, separators=(",", ":")) + "\n")
