"""Link existing Zero graph operations and observer to the consumer extension."""

from shared_v import work, study
from pathlib import Path
import subprocess
import shutil

target = work / "native"
target.mkdir(exist_ok=True, parents=True)
old = study.parent / "acquire/graph"
for src in [old / "choice.rs", old / "facts.rs", *study.glob("*.rs")]:
    shutil.copyfile(src, target / src.name)
source = (old / "main.rs").read_text()
for a, b in [
    ("mod choice;", "mod choice;\nmod consume;\nmod relations;\nmod observer;"),
    ('pin(b"zero-v-othello/1")', 'pin(b"zero-v-consume/1")'),
    ('_ => return Err("bad operation".into()),', "_ => consume::run(rec, &x)?,"),
    (
        "let args: Vec<_> = env::args().collect();",
        'let args: Vec<_> = env::args().collect();\n    if args[1].starts_with("use-") {consume::driver(&args); return;}',
    ),
]:
    assert source.count(a) == 1, a
    source = source.replace(a, b)
(target / "main.rs").write_text(source)
(dep,) = Path("target/release/deps").glob("libknotrail-*.rlib")
args = [
    "--edition=2021",
    target / "main.rs",
    "-L",
    dep.parent,
    "--extern",
    f"knotrail={dep}",
]
subprocess.run(
    [
        "clippy-driver",
        *args,
        "-D",
        "warnings",
        "--emit",
        "metadata",
        "-o",
        work / "lint.rmeta",
    ],
    check=True,
)
subprocess.run(
    ["rustc", *args, "-O", "-C", "codegen-units=1", "-o", work / "learn"], check=True
)
