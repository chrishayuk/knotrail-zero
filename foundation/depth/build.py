"""Stage native execution in ignored scratch. Leave frozen championship sources alone."""

from pathlib import Path
import subprocess, shutil, sys

d = Path("foundation/depth")
w = Path("work/depth")
w.mkdir(exist_ok=True, parents=True)
if "o" in sys.argv or len(sys.argv) == 1:
    if not Path("work/novel/consumer.rs").is_file():
        subprocess.run(["python3", "foundation/novel/build.py"], check=True)
    for p in Path("work/novel").glob("*.rs"):
        shutil.copyfile(p, w / p.name)
    (w / "othello.rs").write_text(
        (w / "consumer.rs").read_text() + "\n" + (d / "native.rs").read_text()
    )
    for name, flags in [("o.lib", ["--crate-type=cdylib"]), ("o-player", [])]:
        subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "-O",
                "-Ccodegen-units=1",
                *flags,
                w / "othello.rs",
                "-o",
                w / name,
            ],
            check=True,
        )
if "c" in sys.argv or len(sys.argv) == 1:
    cup = Path("foundation/cup")
    toml = (
        (cup / "Cargo.toml")
        .read_text()
        .replace(
            "[[bin]]",
            '[lib]\nname="transfer"\ncrate-type=["cdylib"]\npath="consumer.rs"\n[[bin]]',
        )
        .replace("cup-c4", "c-player")
    )
    (w / "Cargo.toml").write_text(toml)
    shutil.copyfile(cup / "Cargo.lock", w / "Cargo.lock")
    code = (d / "c4.rs").read_text() + "\n" + (d / "native.rs").read_text()
    for p in ["consumer.rs", "c4.rs"]:
        (w / p).write_text(code)
    subprocess.run(
        [
            "cargo",
            "build",
            "--offline",
            "--locked",
            "-j1",
            "--release",
            "--manifest-path",
            w / "Cargo.toml",
            "--target-dir",
            "championship2/target",
        ],
        check=True,
    )
    for src, target in [("libtransfer.dylib", "c.lib"), ("c-player", "c-player")]:
        shutil.copy2(Path("championship2/target/release") / src, w / target)
