"""Link the frozen tournament roster to Zero III without editing Championship I."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys

root = Path("work/ii")
build = root / "field"
dest = root / "fixed"
dest.mkdir(parents=True, exist_ok=True)
src = build / "src/bin/zero"
shutil.copytree("src/bin/zero", src, dirs_exist_ok=True)
(driver,) = src.rglob("equivalence/tournament.rs")
raw = driver.read_text()
assert raw.count("match stage {") == 1
driver.write_text(
    raw.replace(
        "match stage {",
        """match stage {
        s if s.starts_with("ii-") => second::run(d, s),""",
    )
    + "\nmod second;\n"
)
shutil.copy("championship2/field.rs", driver.with_suffix("") / "second.rs")
(build / "bench").mkdir(exist_ok=True)
shutil.copy("bench/c4-seed-1.model", build / "bench")
shutil.copy("results/championship2/openings.txt", build)
(build / "Cargo.toml").write_text(
    """[package]
name = "ii-field"
version = "0.1.0"
edition = "2021"
publish = false
[workspace]
[dependencies]
knotrail-zero = { path="../../.." }
zero-iii = { path="../../../championship2" }
libc="0.2"
"""
)
subprocess.run(
    [
        "cargo",
        "build",
        "--offline",
        "--release",
        "-j2",
        "--manifest-path",
        build / "Cargo.toml",
        "--target-dir",
        "championship2/target",
    ],
    check=True,
)
sys.path.insert(0, "neural")
from external import cases  # noqa: E402

rows = cases()
assert len(rows) == 6705
(root / "positions.txt").write_text("".join(r["moves"] + "\n" for r in rows))


def run(stage):
    target = dest / (stage + ".txt")
    tmp = target.with_suffix(".tmp")
    if target.exists():
        raise FileExistsError(target)
    print("Start", stage, flush=True)
    with tmp.open("w") as f:
        subprocess.run(
            [
                "championship2/target/release/zero",
                "select",
                "--threads",
                "1",
                "--scratch",
                str(root),
                "--results",
                "results/tournament",
                "--stage",
                "continue-adv-cap-acc-inter-trust-sym-eq-cup-ii-" + stage,
            ],
            check=True,
            stdout=f,
        )
    tmp.replace(target)
    print("Done", stage, flush=True)


jobs = ["positions", "duels", "league"] + [
    "ladder-" + p
    for p in (
        "iii-direct",
        "iii-guided",
        "iii-champion",
        "pooled-3",
        "joint-mirror",
        "mirror-ema",
    )
]
with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(run, sys.argv[1:] or jobs))
