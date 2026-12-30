"""Build private analysis binaries using only existing game and policy code."""

from pathlib import Path
import shutil, subprocess

repo = Path("search-study/xii")
for game in ("o", "c"):
    d = Path("work/xii") / game
    d.mkdir(exist_ok=True, parents=True)
    if game == "c":
        for name in (
            "policy",
            "game",
            "model",
            "rng",
            "policy/regions",
            "policy/specialists",
        ):
            f = Path(name + ".rs")
            (d / f).parent.mkdir(exist_ok=True)
            shutil.copyfile(Path("src") / f, d / f)
        head = """#![allow(dead_code)]
mod game; mod policy; mod rng; mod model;
use game::{State,C4 as ENV};
use policy::CompiledPolicy;
use std::{collections::HashMap,fs};
"""
    else:
        for f in Path("work/x/play-src").glob("*.rs"):
            if f.name != "main.rs":
                shutil.copyfile(f, d / f.name)
        head = (
            Path("search-study/vi/exam.rs").read_text().split("    fn force(")[0]
            + "}\n"
        )
        head = head.replace("use rng::Rng;", "")
    (d / "main.rs").write_text(head + (repo / "experiment.rs").read_text())
    for cmd in (
        ["clippy-driver", "-Dwarnings", "--emit", "metadata", "-o", d / "check.rmeta"],
        ["rustc", "-O", "-Ccodegen-units=1", "-o", d / "run"],
    ):
        subprocess.run(
            [*cmd, "--edition=2021", "--cfg", game, d / "main.rs"], check=True
        )
