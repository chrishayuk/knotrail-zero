"""Link the frozen Zero V callbacks into a separate VI learner. No dependency edits."""

from pathlib import Path
import subprocess
import shutil
import sys

here = Path("search-study/vi")
old = here.parent / "consume"
lab = Path("work/vi")
out = lab / "native"
out.mkdir(exist_ok=True, parents=True)


def edit(t, a, b):
    assert t.count(a) == 1, a
    return t.replace(a, b)


def between(t, a, b, new):
    i = t.index(a)
    return t[:i] + new + t[t.index(b, i) :]


def build():
    gate = "--gate" in sys.argv
    reuse = "--reuse" in sys.argv
    assert not (gate and reuse)
    for d in [here.parent / "acquire/graph", old, here]:
        for p in d.glob("*.rs"):
            shutil.copyfile(p, out / p.name)
    main = (out / "main.rs").read_text()
    main = edit(
        main, "mod choice;", "mod choice; mod consume; mod observer; mod relations;"
    )
    main = edit(main, "zero-v-othello/1", "zero-vi-syllabus/1")
    main = edit(
        main, '_ => return Err("bad operation".into()),', "_ => consume::run(rec, &x)?,"
    )
    main = edit(
        main,
        "let args: Vec<_> = env::args().collect();",
        """let args: Vec<_> = env::args().collect();
 if args[1].starts_with("use-") {consume::driver(&args);return;}
 if args[1].starts_with("vi-") {consume::experiment(&args);return;}""",
    )
    if gate:
        for name in ["model", "policy", "game"]:
            original = lab / "qualification" / (name + ".rs")
            shutil.copyfile(original, out / original.name)
            main += f"\n#[allow(dead_code)] mod {name};\n"
        main = edit(main, "zero-vi-syllabus/1", "zero-vi-syllabus/game-gate-1")
    if reuse:
        main = edit(main, "zero-vi-syllabus/1", "zero-vi-syllabus/conditions-1")
    (out / "main.rs").write_text(main)
    v = (old / "consume.rs").read_text()
    # Reuse the original derivative, optimizer, term evaluator and table interpreter.
    fn = v[v.index("fn emit(") : v.index("fn grade(")]
    fn = between(
        fn,
        "    let base = terms.len();",
        "    let observed =",
        '    terms = if FAMILIES[m as usize]=="G" {screen(terms,wave,x[0],sizes,&logits,y)} else {menu(terms,m,wave,x[7],x.len()-8)};\n',
    )
    fn = fn.replace("fn emit(", "fn propose_six(").replace(
        "g as usize + 7", "g as usize + 8"
    )
    v = edit(
        v,
        '"quiet" => vec![],',
        """"quiet" => vec![],
 "vi_invent" => propose_six(x),
 "vi_test" => consequence(x),
 "vi_index" => directory(x),""",
    )
    if gate:
        v = edit(
            v,
            '"quiet" => vec![],',
            '"quiet" => vec![], "vi_games" => continuation::games(x),',
        )
    (out / "consume.rs").write_text(v + "\n" + fn + '\ninclude!("six.rs");\n')
    (dep,) = Path("target/release/deps").glob("libknotrail-*.rlib")
    args = [
        "--edition=2021",
        out / "main.rs",
        "-L",
        dep.parent,
        "--extern",
        f"knotrail={dep}",
    ]
    if gate:
        args.extend(["--cfg", "gate"])
    if reuse:
        args.extend(["--cfg", "reuse"])
    subprocess.run(
        [
            "clippy-driver",
            *args,
            "-Dwarnings",
            "--emit",
            "metadata",
            "-o",
            lab / "check.rmeta",
        ],
        check=True,
    )
    subprocess.run(
        [
            "rustc",
            *args,
            "-O",
            "-Ccodegen-units=1",
            "-o",
            lab / ("gate" if gate else "reuse" if reuse else "learn"),
        ],
        check=True,
    )


if __name__ == "__main__":
    build()
