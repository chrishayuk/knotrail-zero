"""Apply two explicit support minima to an isolated copy of the Learn consumer."""

from common import out, write, Path
import shutil
import subprocess
import hashlib

src = Path("work/f2/consumer")
target = src / "target/release"
dest = out / "src"
shutil.copytree(src / "src", dest, dirs_exist_ok=True)


def patch(file, old, new):
    text = file.read_text()
    assert text.count(old) == 1
    file.write_text(text.replace(old, new))


f = dest / "foundation.rs"
patch(
    f,
    "search.offer(rule, eligible, || {\n                                panel",
    "search.offer(rule, eligible, || {\n                                let mut evidence = panel",
)
patch(
    f,
    ".sum()\n                            });",
    """.filter(|&v| v != 0);
                                let (n,total)=evidence.by_ref().fold((0,0),|(n,t),v|(n+1,t+v));
                                if n>=16 {total} else {0}
                            });""",
)
s = dest / "foundation/store.rs"
patch(
    s,
    "let ok = accept(&result)",
    "let ok = result.improved + result.degraded >= 8 && accept(&result)",
)
patch(s, '"net-positive-full-coverage-v1"', '"net-positive-support16-8-v1"')
args = [
    "rustc",
    "--edition=2021",
    "-O",
    "-C",
    "codegen-units=1",
    "-L",
    str(target / "deps"),
]
for lib in ["knotrail", "knotrail_learn", "learn_qualification", "serde", "serde_json"]:
    [p] = (target / "deps").glob(f"lib{lib}-*.rlib")
    args += ["--extern", f"{lib}={p}"]
for p in target.glob("build/*/out/*.a"):
    args += ["-L", str(p.parent)]
subprocess.run(args + [str(dest / "main.rs"), "-o", str(out / "repair")], check=True)
write(
    out / "sources.json",
    {
        str(p.relative_to(dest)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in dest.rglob("*.rs")
    },
)
