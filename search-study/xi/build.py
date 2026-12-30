"""Reuse the existing compiled policy and the exact acquisition gradient in a local adapter."""

from pathlib import Path
import shutil, subprocess

d = Path("work/xi/port")
d.mkdir(exist_ok=True, parents=True)
for src in Path("work/x/play-src").glob("*.rs"):
    if src.name != "main.rs":
        shutil.copyfile(src, d / src.name)
core = (
    Path("search-study/vi/exam.rs")
    .read_text()
    .split("    fn force(")[0]
    .replace("use rng::Rng;", "")
)
source = Path("work/x/learn-src/consume.rs").read_text()
gradient = source[source.index("fn derivative(") :].split("#[derive")[0]
file = d / "main.rs"
file.write_text(
    core + "}\n" + gradient + Path(__file__).with_name("masks.rs").read_text()
)
for cmd in (
    ["clippy-driver", "-Dwarnings", "--emit", "metadata", "-o", d / "check.rmeta"],
    ["rustc", "-O", "-Ccodegen-units=1", "-o", d / "masks"],
):
    subprocess.run([*cmd, "--edition=2021", file], check=True)
