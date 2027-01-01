"""Reuse the XIII judging code and XII sampling/minimax functions from source."""

from pathlib import Path
import subprocess, shutil

d = Path("work/xiv")
d.mkdir(exist_ok=True, parents=True)
for name in ["policy", "game", "rng", "model", "policy/regions", "policy/specialists"]:
    f = Path(name + ".rs")
    (d / f).parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(Path("src") / f, d / f)
body = Path("search-study/xii/experiment.rs").read_text()
arm = Path("search-study/xiii/judge.rs").read_text()
body = (
    body[: body.index("#[cfg(c)]\nstruct Panel")]
    + Path("search-study/xiv/panel.rs").read_text()
    + body[body.index("struct Row") :]
)
body = body[: body.index("fn choices(")] + arm + body[body.index("type Cache =") :]
body = (
    body[: body.index('            "history" =>')]
    + body[body.index('            "proof" =>') :]
)
body = body.replace(
    "models.iter().map(|z| z.alpha(&d.features)).collect()",
    "judgments(&models,&context(s,&d))",
).replace("d.features);", "context(s,&d));")
body = body.replace(
    "    let p = Panel::load",
    '    if args[1]=="screen" {screen(&args[2],args[3]=="add",&args[4]);return;}\n    let p = Panel::load',
)
head = """#![allow(dead_code)]
mod game; mod policy; mod rng; mod model;
use game::{State,C4 as ENV};
use policy::CompiledPolicy;
use std::{collections::HashMap,fs};
"""
main = d / "main.rs"
main.write_text(head + body)
for cmd in (
    ["clippy-driver", "-Dwarnings", "--emit", "metadata", "-o", d / "check.rmeta"],
    ["rustc", "-O", "-Ccodegen-units=1", "-o", d / "run"],
):
    subprocess.run([*cmd, "--edition=2021", "--cfg", "c", main], check=True)
