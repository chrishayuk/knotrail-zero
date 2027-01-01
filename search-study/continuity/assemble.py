"""Use the archived port, replacing only the driver in the scratch copy."""

from common import lab, root, use
import subprocess
import runpy
import sys

p = lab / "port"
if "base" in sys.argv:
    runpy.run_path(str(use / "build.py"))
src = (p / "channels.rs").read_text()
src = src.replace("676101 + k as u64", "677101 + k as u64")
assert "677101 + k" in src
src = src.split("// CONTINUITY")[0] + "// CONTINUITY\n"
driver = (p / "main.rs").read_text().split("fn main()")[0]
driver += "fn main(){let mut args=std::env::args().skip(1);let op=args.next().unwrap();let k=args.next().unwrap().parse().unwrap();match op.as_str(){"
for path in sorted(root.glob("*.rs")):
    src += path.read_text() + "\n"
    driver += f'"{path.stem}"=>channels::{path.stem}(k),'
driver += (
    '"teacher"=>channels::teacher(k),"inspect"=>channels::inspect(k),_=>panic!()}}'
)
(p / "main.rs").write_text(driver)
(p / "channels.rs").write_text(src)
subprocess.run(
    [
        "rustc",
        "--edition=2021",
        "-O",
        "-C",
        "codegen-units=1",
        "main.rs",
        "-o",
        "../next",
    ],
    cwd=p,
    check=True,
)
