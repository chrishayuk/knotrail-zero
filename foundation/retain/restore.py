"""Write and independently reopen the 18 local Core repositories."""

import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

from tables import read
from audit import digest

if __name__ == "__main__":
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    root = Path("work/night/recovery") / head
    archive = root / "retain-graphs.tar.gz"
    assert (root / "research.bundle").is_file()
    models = {}
    for g in "co":
        for key, fit in read(g + "-fits.gz").items():
            models[f"{g}{key[0]}-{key[1:] or 'release'}"] = fit["model"]
    assert len(models) == 18
    if not archive.exists():
        with tarfile.open(archive, "x:gz", compresslevel=3) as tf:
            for k in models:
                tf.add(Path("work/retain") / k / "state", arcname=k + "/state")
    with tempfile.TemporaryDirectory(dir=root) as temp:
        with tarfile.open(archive) as tf:
            tf.extractall(temp, filter="data")
        for k, v in models.items():
            obj = json.loads(
                subprocess.check_output(
                    ["work/repair2/repair", "export", Path(temp) / k / "state", k[0]]
                )
            )
            assert digest(obj) == digest(v)
    pin = hashlib.sha256(archive.read_bytes()).hexdigest()
    (root / "GRAPHS.sha256").write_text(f"{pin}  {archive.name}\n")
    print("18 repositories reopened", pin)
