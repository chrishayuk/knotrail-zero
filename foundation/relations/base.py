from pathlib import Path
import json, sys, gzip

here = Path(__file__).resolve().parent
parent = here.parent
sys.path.insert(0, str(parent / "abstract"))
from archive import read as earlier, old


def get(name):
    return json.loads(gzip.decompress((here / "results" / f"{name}.gz").read_bytes()))


def save(name, value):
    path = here / "results" / f"{name}.gz"
    if path.exists():
        assert get(name) == value
    else:
        path.write_bytes(
            gzip.compress(json.dumps(value, separators=(",", ":")).encode(), mtime=0)
        )
