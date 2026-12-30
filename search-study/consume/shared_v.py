from pathlib import Path
import csv
import gzip
import io
import json
import sys
import subprocess
import tempfile
import hashlib
import numpy as np

study = Path("search-study/consume")
res = study / "results"
work = Path("work/consume")
prev = study.parent / "acquire" / "results"
past = study.parent / "persist"
sys.path.insert(0, str(past))


def store(name, data):
    if isinstance(data, str):
        data = data.encode()
    p = res / name
    if p.exists():
        assert p.read_bytes() == data, name
    else:
        tmp = p.with_suffix(".writing")
        tmp.write_bytes(data)
        tmp.replace(p)


def table(name, header, rows):
    b = io.StringIO()
    w = csv.writer(b, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    store(name, b.getvalue())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def interval(d):
    a = np.asarray(d, dtype=float)
    r = 1.96 * a.std(ddof=1) / np.sqrt(len(a))
    return [round(t, 6) for t in (a.mean(), a.mean() - r, a.mean() + r)]


def load(f):
    return json.loads(gzip.decompress(f.read_bytes()))


def run(*args):
    return subprocess.check_output(["work/acquire/graph", *map(str, args)], text=True)


def graph(xy, source="review-0-chain", drop=False):
    with tempfile.TemporaryDirectory(dir=work) as d:
        root = Path(d)
        db = root / "state"
        db.write_bytes(gzip.decompress((prev / (source + ".sqlite.gz")).read_bytes()))
        (root / "in").write_bytes(np.array(xy, dtype="<u8").T.tobytes())
        run("facts-drop" if drop else "facts-predict", db, root / "in", root / "out")
        v = np.fromfile(root / "out", "<u8").reshape(-1, len(xy))
        return v if drop else v[::-1]
