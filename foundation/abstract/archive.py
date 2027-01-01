from pathlib import Path
import gzip, json, sys

here = Path(__file__).resolve().parent
quiet = here.parent / "quiet"
sys.path.insert(0, str(quiet))
from assess import load as old


def read(k):
    return old(k, here / "results")


def record(k, x):
    p = here / "results" / f"{k}.gz"
    if p.exists():
        assert read(k) == x
    else:
        p.write_bytes(
            gzip.compress(json.dumps(x, separators=(",", ":")).encode(), mtime=0)
        )
