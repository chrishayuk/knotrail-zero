"""Use a new ignored scratch directory, leaving JUDGEMENT untouched."""

from logbook import here, judgement, lab
import sys
import runpy
import subprocess

lab.mkdir(parents=True, exist_ok=True)
if "base" in sys.argv:
    runpy.run_path(str(judgement / "assemble.py"))
p = lab / "port"
f = p / "channels.rs"
f.write_text(
    f.read_text().split("// ADDRESS PORT")[0]
    + "// ADDRESS PORT\n"
    + (here / "address.rs").read_text()
)
f = p / "main.rs"
s = f.read_text()
if '"maps"=>' not in s:
    assert s.count('"teacher"=>') == 1
    f.write_text(
        s.replace(
            '"teacher"=>',
            '"maps"=>channels::maps(),"scan"=>channels::scan(),"teacher"=>',
        )
    )
subprocess.run(
    [
        "rustc",
        "--edition=2021",
        "-C",
        "codegen-units=1",
        "-O",
        "main.rs",
        "-o",
        "../direct",
    ],
    cwd=p,
    check=True,
)
