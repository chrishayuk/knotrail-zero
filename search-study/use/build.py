"""Build on the frozen port without changing either prior experiment."""

import subprocess
from base import root, lab, util
import qualify
from assess import levels
from mine import direction, offsets
from transfer import bit

d = lab / "port"
qualify.dst = d
qualify.build()
rules = [m["2048"]["links"] for m in levels()]
assert rules[0] == rules[1] == rules[2]
patterns = rules[0]
sites = [
    [
        bit(x for x in range(64) if x != a and direction(a, x) == (dy, dx))
        for dy, dx, *_ in patterns
    ]
    for a in range(64)
]
(d / "table.rs").write_text(
    f"const SITES:[[u64;8];64]={sites};\nconst OFFSETS:[(i8,i8);8]={offsets};\nconst PATTERNS:[[u8;8];8]={[r[2:] for r in patterns]};\n"
)
src = (util.iv / "channels.rs").read_text().split("pub fn lessons")[0]
src += (util.root / "witness.rs").read_text().replace("//!", "//")
for path in sorted(root.glob("*.rs")):
    src += "\n" + path.read_text()
(d / "channels.rs").write_text(src)
driver = (
    (d / "main.rs").read_text().split("fn main()")[0]
    + "fn main(){let mut args=std::env::args().skip(1);let op=args.next().unwrap();let k=args.next().unwrap().parse().unwrap();match op.as_str(){"
)
for path in sorted(root.glob("*.rs")):
    driver += f'"{path.stem}"=>channels::{path.stem}(k),'
(d / "main.rs").write_text(driver + "_=>panic!()}}")
subprocess.run(
    ["rustc", "--edition=2021", "-C", "codegen-units=1", "-O", "main.rs", "-o", "play"],
    cwd=d,
    check=True,
)
