"""Write and independently reopen the 42 local Core repositories."""

import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

from score import read
from reconstruct import digest

if __name__ == "__main__":
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    root = Path("work/night/recovery") / head
    archive = root / "consequence-graphs.tar.gz"
    assert (root / "research.bundle").is_file()
    models = {}
    for label in ("solo", "replica"):
        for h, r in read(label + ".gz").items():
            models[f"o{h}-solo"] = r["model"]
    for k, v in read("programs.gz").items():
        if not k.endswith("future2"):
            models["o" + k] = v["model"]
    assert len(models) == 42
    if not archive.exists():
        with tarfile.open(archive, "x:gz", compresslevel=3) as tf:
            for k in models:
                tf.add(Path("work/consequences") / k / "state", arcname=k + "/state")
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
    print("42 repositories reopened", pin)
