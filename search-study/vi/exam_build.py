from pathlib import Path
import shutil
import subprocess

src = Path("search-study/vi")
lab = Path("work/vi")
d = lab / "qualification"
d.mkdir(exist_ok=True)
for m in "dump game mcts model policy rng".split():
    f = Path("work/consume/player") / (m + ".rs")
    shutil.copyfile(f, d / f.name)
game = d / "game.rs"
game.write_text(
    game.read_text().replace("v & v.wrapping_neg()", "v.isolate_lowest_one()")
)
for m in ["observer", "relations"]:
    f = src.parent / "consume" / (m + ".rs")
    shutil.copyfile(f, d / f.name)
shutil.copyfile(src / "exam.rs", d / "main.rs")
args = ["--edition=2021", d / "main.rs"]
subprocess.run(
    [
        "clippy-driver",
        *args,
        "-Dwarnings",
        "--emit",
        "metadata",
        "-o",
        lab / "exam.rmeta",
    ],
    check=True,
)
subprocess.run(
    ["rustc", *args, "-O", "-Ccodegen-units=1", "-o", lab / "exam"], check=True
)
