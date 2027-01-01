"""Compile a private-branch reader and a direct-match adapter, both local."""

from pathlib import Path
import shutil
import subprocess

lab = Path("work/x")
for part, src in [("play", "work/ix/port"), ("learn", "work/vii/transfer/native")]:
    d = lab / (part + "-src")
    d.mkdir(exist_ok=True, parents=True)
    for file in Path(src).glob("*.rs"):
        shutil.copyfile(file, d / file.name)
    args = ["--edition=2021", d / "main.rs"]
    if part == "learn":
        (dep,) = Path("target/release/deps").glob("libknotrail-*.rlib")
        args += ["--cfg", "reuse", "-L", dep.parent, "--extern", f"knotrail={dep}"]
        f = d / "six.rs"
        t = f.read_text()
        anchor = '        "vi-show" =>'
        assert t.count(anchor) == 1
        f.write_text(
            t.replace(
                anchor,
                '        "vi-x-offer" => report(&st, r.head("private/0/0").unwrap().unwrap()),\n'
                + anchor,
            )
        )
    else:
        base = Path("search-study/vi/exam.rs").read_text().split("    fn force(")[0]
        (d / "main.rs").write_text(
            base.replace("use rng::Rng;", "")
            + "}\n"
            + Path(__file__).with_name("play.rs").read_text()
        )
    for cmd in (
        ["clippy-driver", "-Dwarnings", "--emit", "metadata", "-o", d / "check.rmeta"],
        ["rustc", "-O", "-Ccodegen-units=1", "-o", lab / part],
    ):
        subprocess.run([*cmd, *args], check=True)
