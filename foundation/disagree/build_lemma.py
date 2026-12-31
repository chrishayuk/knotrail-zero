from pathlib import Path
import subprocess, shutil

src = Path("foundation/gap")
w = Path("work/disagree-code")
(w / "src").mkdir(parents=True, exist_ok=True)
for f in ["Cargo.lock", "Cargo.toml", "src/old.rs"]:
    shutil.copy(src / f, w / f)
with (w / "Cargo.toml").open("a") as out:
    out.write('\n[[bin]]\nname="fragment"\npath="src/main.rs"\n')
s = (src / "src/main.rs").read_text()


def replace(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)


replace(
    "    b.row(ROOT, root);",
    """    b.ed.push(Edit::PutNode(ROOT+2_000_000,body("bindings",&[])));
    record_fragment(&mut b,&v);
    root.push(("bindings",ROOT+2_000_000));
    b.row(ROOT, root);""",
)
replace(
    "for link in &edges[1..] {",
    """assert_eq!(target(edges.last().unwrap(),"bindings"),ROOT+2_000_000);
    for link in &edges[1..edges.len()-1] {""",
)
replace('json!({"plan":p,', 'json!({"fragment":read_fragment(g),"plan":p,')
(w / "src/main.rs").write_text(s + Path("foundation/disagree/lemma.rs").read_text())
subprocess.run(
    [
        "cargo",
        "build",
        "--offline",
        "--release",
        "--bin",
        "fragment",
        "--locked",
        "--manifest-path",
        w / "Cargo.toml",
        "--target-dir",
        "target",
        "-j1",
    ],
    check=True,
)
