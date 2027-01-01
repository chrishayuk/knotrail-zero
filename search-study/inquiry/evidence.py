from pathlib import Path
import sys
import io
import csv
import gzip

here = Path("search-study/inquiry")
out = here / "results"
sys.path.insert(0, str(here.parent / "address"))
import logbook as archive  # noqa: E402,F401


def save(name, data):
    if isinstance(data, str):
        data = data.encode()
    p = out / name
    if p.exists():
        assert p.read_bytes() == data, name
    else:
        p.write_bytes(data)


def table(file, header, rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(file, f.getvalue())


def read(file):
    return gzip.decompress((out / file).read_bytes()).decode().splitlines()
