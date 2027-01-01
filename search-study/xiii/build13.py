"""Compile against the frozen XII shared scorer without changing its sources."""

from pathlib import Path
import subprocess, shutil

src = Path("search-study/xii")
repo = Path("search-study/xiii")
body = (src / "experiment.rs").read_text()
body = body.replace(
    "    let a = winner(&rows, 0.);",
    "    from_rows(s,rows)\n}\nfn from_rows(s:State,rows:Vec<Row>)->Decision{\n    let a = winner(&rows, 0.);",
)
body = (
    body[: body.index("fn choices(")]
    + (repo / "judge.rs").read_text()
    + body[body.index("type Cache =") :]
)
body = body.replace(
    "models.iter().map(|z| z.alpha(&d.features)).collect()",
    "judgments(&models,&context(s,&d))",
).replace("d.features);", "context(s,&d));")
for g in ("o", "c"):
    d = Path("work/xiii") / g
    d.mkdir(parents=True, exist_ok=True)
    previous = Path("work/xii") / g
    raw = (previous / "main.rs").read_text()
    assert raw.endswith((src / "experiment.rs").read_text())
    for f in previous.rglob("*.rs"):
        if f.name != "main.rs":
            target = d / f.relative_to(previous)
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(f, target)
    main = d / "main.rs"
    main.write_text(raw.removesuffix((src / "experiment.rs").read_text()) + body)
    for cmd in (
        ["clippy-driver", "-Dwarnings", "--emit", "metadata", "-o", d / "check.rmeta"],
        ["rustc", "-O", "-Ccodegen-units=1", "-o", d / "run"],
    ):
        subprocess.run([*cmd, "--edition=2021", "--cfg", g, main], check=True)
