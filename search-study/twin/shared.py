from pathlib import Path
import sys
import csv
import io
import os

here = Path("search-study/twin")
out = here / "results"

external = Path("work/twin")
lab = external
if tag := os.environ.get("TWIN_RUN"):
    assert tag.isalnum() and tag.isascii()
    lab = Path("work") / ("twin-" + tag)
    out = lab / "results"
    out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(here.parent / "intuition"))
import record  # noqa: E402,F401

sys.path.insert(0, str(here))


def write(name, data):
    if isinstance(data, str):
        data = data.encode()
    dest = out / name
    if dest.exists():
        assert dest.read_bytes() == data, name
    else:
        dest.write_bytes(data)


def table(file, h, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(h.split())
    w.writerows(rows)
    write(file, buf.getvalue())
