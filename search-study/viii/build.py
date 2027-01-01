"""Extract compiled inference only, without any endgame routines."""

from pathlib import Path
import subprocess
import shutil

d = Path("work/viii/port")
d.mkdir(exist_ok=True, parents=True)
for source in Path("work/vi/qualification").glob("*.rs"):
    if source.name != "main.rs":
        shutil.copyfile(source, d / source.name)
core = Path("search-study/vi/exam.rs").read_text().split("    fn force(")[0]
main = d / "main.rs"
main.write_text(core + "}\n" + Path(__file__).with_name("lesson.rs").read_text())
for cmd in (
    ["clippy-driver", "-Dwarnings", "--emit", "metadata", "-o", d / "check.rmeta"],
    ["rustc", "-O", "-Ccodegen-units=1", "-o", d / "lesson"],
):
    subprocess.run([*cmd, "--edition=2021", main], check=True)
