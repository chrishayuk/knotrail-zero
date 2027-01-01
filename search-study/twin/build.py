from shared import out, lab, here
from pathlib import Path
import json
import subprocess

src = Path("championship2/src")
body = (
    (src / "lib.rs")
    .read_text()
    .replace("let scores = self.scores(&s, true);", "let scores = refine(self,&s);")
)
clock = (
    (src / "main.rs")
    .read_text()
    .split("fn main()")[0]
    .replace("use zero_iii::{parse, Engine, Role};", "")
)
models = [
    json.loads((out / f"c4-{arm}-{k}.json").read_text())
    for arm in ["invent", "atomic"]
    for k in range(3)
]
expr = []
for m in models:
    m["head"][7] += m["extra"]
    terms = ",".join(f"({i},{j},{str(t).lower()},{w})" for i, j, t, w in m["terms"])
    expr.append(f"({m['head']},&[{terms}])")
tables = "const MODELS:[Model;6]=[" + ",".join(expr) + "];"
cells = [
    r.split()[3:]
    for r in Path("results/championship/direct.model").read_text().splitlines()
    if r.startswith("move-term ")
]
tables += (
    "const MASKS:[&[(i32,i32,u8)];480]=["
    + ",".join("&[" + ",".join("(" + x + ")" for x in row) + "]" for row in cells)
    + "];"
)
(lab / "c4.rs").write_text(body + clock + tables + (here / "driver.rs").read_text())
d = Path("championship2/target/release/deps")
args = [
    "rustc",
    "-O",
    "--edition=2021",
    "-C",
    "codegen-units=1",
    lab / "c4.rs",
    "-L",
    d,
    "-o",
    lab / "c4",
]
for name in ("libc", "knotrail_zero"):
    (p,) = d.glob(f"lib{name}-*.rlib")
    args.extend(["--extern", f"{name}={p}"])
subprocess.run(args, check=True)
for k in range(3):
    rows = [r.split() for r in (out / f"parity-{k}.txt").read_text().splitlines()]
    for arm, col in [(k, 2), (3 + k, 1)]:
        payload = "".join(f"0 0 {arm} {r[0]}\n" for r in rows)
        check = subprocess.check_output(
            [lab / "c4"], input=payload, text=True
        ).splitlines()
        diff = [
            (r, s) for r, s in zip(rows, check, strict=True) if s.split()[0] != r[col]
        ]
        print(k, col, len(rows), len(diff), diff[:2])
        assert not diff
