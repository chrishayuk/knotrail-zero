"""Recreate the previous Othello port in this study's scratch directory."""

from journal import work, prev, use, root
import os
import runpy
import subprocess
import sys

os.environ["USE_WORK"] = str(work)
sys.path.insert(0, str(use))
p = work / "port"
if "base" in sys.argv:
    runpy.run_path(str(use / "build.py"))
src = (p / "channels.rs").read_text().split("// JUDGEMENT")[0]
if "base" in sys.argv:
    assert src.count("676101 + k") == src.count("games: 128,") == 1
    src = src.replace("676101 + k", "679101 + k").replace("games: 128,", "games: 192,")
src += "// JUDGEMENT\n" + (prev / "engine.rs").read_text()
driver = (p / "main.rs").read_text().split("fn main()")[0]
driver += "fn main(){let mut args=std::env::args().skip(1);let op=args.next().unwrap();let k=args.next().unwrap().parse().unwrap();match op.as_str(){"
for path in sorted(root.glob("*.rs")):
    src += "\n" + path.read_text()
    driver += f'"{path.stem}"=>channels::{path.stem}(k),'
driver += '"teacher"=>channels::teacher(k),"engine"=>channels::engine(k),"inspect"=>channels::inspect(k),_=>panic!()}}'
(p / "channels.rs").write_text(src)
(p / "main.rs").write_text(driver)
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
