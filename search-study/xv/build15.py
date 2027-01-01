"""Reuse the previous two generated modules in an isolated build directory."""

import shutil, subprocess
from pathlib import Path


def build(g, live=False, conflict=False):
    src = Path("work/xiv" if g == "c" else "work/xiii/o")
    d = Path("work/xv") / g
    d.mkdir(exist_ok=True, parents=True)
    for f in src.rglob("*.rs"):
        target = d / f.relative_to(src)
        target.parent.mkdir(exist_ok=True, parents=True)
        if f.name != "main.rs":
            shutil.copyfile(f, target)
    raw = (src / "main.rs").read_text()
    assert "END + 5" in raw and '|| (kind == "train" && ply >= 8)' in raw
    raw = (
        raw.replace("END + 5", "END")
        .replace('|| (kind == "train" && ply >= 8)', "")
        .replace("(ply == depth )", "ply == depth")
    )
    if g == "c":
        raw = raw.replace(
            "off.terms[i].weight = 0.;",
            """for u in &fields[3..] {
            off.terms[u.parse::<usize>().unwrap()].weight=0.;
        }
        on=off.clone();
        on.terms[i].weight=archive(fields[0],"100-reference").terms[i].weight;""",
        )
    if live:
        raw = (
            raw[: raw.index("fn main()")] + Path("search-study/xv/live.rs").read_text()
        )
    name = "live" if live else "run"
    if conflict:
        raw = raw.replace("0..10_000_000", "0..14_000_000")
        name = "conflict"
        raw = raw.replace(
            "let mut seen = HashSet::new();",
            "let ps:Vec<_>=args[7..].iter().map(|k|Panel::load(k)).collect(); let mut seen = HashSet::new();",
        )
        point = raw.index('            if kind != "train"')
        raw = (
            raw[:point]
            + """
            let mut different=HashSet::new();
            for trial in &ps {
                let d=decide(trial,root);
                if d.a!=d.b {different.insert(d.rows[d.b].m);}
            }
            if different.len()<2 {continue;}
        """
            + raw[point:]
        )
    main = d / (name + ".rs")
    main.write_text(raw)
    for cmd in (
        ["clippy-driver", "-Dwarnings", "--emit", "metadata", "-o", d / "check.rmeta"],
        ["rustc", "-O", "-Ccodegen-units=1", "-o", d / name],
    ):
        subprocess.run([*cmd, "--edition=2021", "--cfg", g, main], check=True)


if __name__ == "__main__":
    for g in "co":
        build(g)
