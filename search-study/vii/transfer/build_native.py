from pathlib import Path
import subprocess
import shutil

base = Path("work/vi/native")
lab = Path("work/vii/transfer")
d = lab / "native"
d.mkdir(parents=True, exist_ok=True)
for src in base.glob("*.rs"):
    shutil.copyfile(src, d / src.name)
main = d / "main.rs"
assert "zero-vi-syllabus/conditions-1" in main.read_text()
main.write_text(
    main.read_text().replace("zero-vi-syllabus/conditions-1", "zero-vii-reconfigure/1")
)
f = d / "six.rs"
t = f.read_text()
a = '        "vi-show" =>'
assert t.count(a) == 1
t = t.replace(
    a,
    '        "vi-edit" => reconfigure(&mut r, &mut st, &fs::read(&a[3]).unwrap()),\n'
    + a,
)
f.write_text(t + "\n" + Path(__file__).with_name("edit.rs").read_text())
(dep,) = Path("target/release/deps").glob("libknotrail-*.rlib")
args = [
    "--edition=2021",
    "--cfg",
    "reuse",
    d / "main.rs",
    "-L",
    dep.parent,
    "--extern",
    f"knotrail={dep}",
]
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
    ["rustc", *args, "-O", "-Ccodegen-units=1", "-o", lab / "learn"], check=True
)
