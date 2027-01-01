from pathlib import Path
import csv
import io
import json
import sys

sys.path.insert(0, "search-study/iv")
root = Path("search-study/persist")
out = root / "results"
iv = root.parent / "iv"
programs = json.loads((iv / "results/layers.json").read_text())


def save(name, data):
    path = out / name
    if isinstance(data, str):
        data = data.encode()
    if path.exists():
        assert path.read_bytes() == data, name
    else:
        path.write_bytes(data)


def table(name, keys, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(keys.split())
    w.writerows(rows)
    save(name, buf.getvalue())
