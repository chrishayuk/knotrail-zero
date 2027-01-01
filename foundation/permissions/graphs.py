"""Verify disposable copies from the six-repository local recovery archive."""

from generate import lab, out, load
from base import adapter
import tarfile
import tempfile
import hashlib
from pathlib import Path


def main():
    target = lab / "new-graphs.tar.gz"
    fits = load(out / "new.gz")
    if not target.exists():
        temp = target.with_suffix(".part")
        with tarfile.open(temp, "w:gz") as archive:
            for h in fits:
                archive.add(lab / "new" / f"o{h}-solo" / "state", arcname=h + "/state")
        temp.replace(target)
    with tempfile.TemporaryDirectory(dir=lab) as d:
        with tarfile.open(target) as archive:
            archive.extractall(d, filter="data")
        for h, fit in fits.items():
            assert (Path(d) / h / "state").read_bytes() == (
                lab / "new" / f"o{h}-solo" / "state"
            ).read_bytes()
            assert (
                adapter.learners.cycle.run(Path(d) / h / "state", "export", "o")
                == fit["model"]
            )
    print(
        "Restored",
        len(fits),
        "graphs",
        target.stat().st_size,
        "bytes",
        hashlib.sha256(target.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    main()
