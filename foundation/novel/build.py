"""Stage existing Direct sources without writing the existing player."""

from pathlib import Path
import subprocess, runpy
from unittest.mock import patch

root = Path("foundation/novel")
tmp = Path("work/novel")
tmp.mkdir(parents=True, exist_ok=True)
# Keep the native builder's frozen profile checks. Compile the temporary library here.
builder = runpy.run_path("foundation/othello/build.py")
builder["build"].__globals__["dst"] = tmp
with patch.object(subprocess, "run") as r:
    builder["build"]()
    assert r.call_count == 1
base = (tmp / "main.rs").read_text()
base = base[: base.index("fn main()")] + (root / "env.rs").read_text()
(tmp / "consumer.rs").write_text(base)
for src, name, cfg in [
    ("consumer.rs", "env.lib", ["--crate-type=cdylib"]),
    ("verify.rs", "proof", ["--cfg", "disc"]),
    ("replay.rs", "replay", ["--cfg", "disc"]),
]:
    file = {
        "consumer.rs": tmp,
        "verify.rs": Path("foundation/two"),
        "replay.rs": Path("foundation/invent"),
    }[src] / src
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-Ccodegen-units=1",
            *cfg,
            file,
            "-o",
            tmp / name,
        ],
        check=True,
    )
