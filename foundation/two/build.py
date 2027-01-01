"""Stage the experimental Learn consumer in scratch. The six frozen builds stay untouched."""

from pathlib import Path
import subprocess, sys, hashlib, shutil

out = Path("work/f2/consumer")
src = out / "src"
(src / "foundation").mkdir(exist_ok=True, parents=True)
candidate = out / "nominate"
(candidate / "src").mkdir(exist_ok=True, parents=True)
api = candidate / "src/lib.rs"
if len(sys.argv) > 1:
    source = Path(sys.argv[1])
    code = (
        subprocess.check_output(
            [
                "git",
                "-C",
                source,
                "show",
                "6705d557b9f06ea9d7a4602024e6bd8ee8321173:experiments/learn/src/lib.rs",
            ]
        )
        if source.is_dir()
        else source.read_bytes()
    )
    assert (
        hashlib.sha256(code).hexdigest()
        == "824b451cfaa7c8fe62428af56338e58548f83bfd779570bff73709cb3f6c3ca9"
    )
    api.write_bytes(code)
assert (
    hashlib.sha256(api.read_bytes()).hexdigest()
    == "824b451cfaa7c8fe62428af56338e58548f83bfd779570bff73709cb3f6c3ca9"
)
# This experimental selector has no imports outside std.
(candidate / "Cargo.toml").write_text(
    """[package]
name="learn-qualification"
version="0.1.0"
edition="2021"
publish=false
"""
)
(out / "Cargo.toml").write_text(
    """[workspace]
members=["nominate"]

[package]
name="zero-f2"
version="0.1.0"
edition="2021"
publish=false

[dependencies]
knotrail-learn="=0.1.0"
learn-qualification={path="nominate"}
knotrail={version="=0.10.2",default-features=false,features=["compute","ordered2","sqlite"]}
serde={version="1",features=["derive"]}
serde_json="1"
"""
)


def replace(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


def section(s, a, b, new):
    return s[: s.index(a)] + new + s[s.index(b, s.index(a)) :]


# Keep the consumer's offer generation, ordering, graph and gain computation.
# Delegate history filtering, eligibility, stable choice and counts.
f = Path("src/foundation.rs").read_text()
f = replace(f, "pub use store::{acquire, begin", "pub use store::{begin")
f = section(
    f,
    "        let previous:",
    "            for feature",
    """        let mut search=learn_qualification::PositiveSearch::new(self.entries.iter().map(|e|e.rule));
        for parent in std::iter::once(None).chain((0..self.entries.len()).map(Some)){
            let eligible=parent.is_none_or(|j|self.entries[j].authority.discovery);
""",
)
f = section(
    f,
    "                            if previous.contains",
    "panel\n                                .rows",
    """                            search.offer(rule,eligible,|| """,
)
f = section(
    f,
    "                                .sum();",
    "                        }\n                    }\n                }\n            }\n        }\n        best.map",
    """                                .sum());
""",
)
f = replace(
    f,
    "best.map(|(r, g)| (r, g, examined))",
    "let n=search.finish(); n.best.map(|(r,g)| (r,g,n.examined))",
)
(src / "foundation.rs").write_text(f)
storage = Path("src/foundation/store.rs").read_text()
storage = replace(
    storage,
    "let mut repo = Repository::open(path, Durability::System).map_err(say)?;\n    let mut store",
    """acquire_mode(path, permission, false)
}
pub fn acquire_mode(path:&Path,permission:Authority,strict:bool)->Result<Json,String>{
    let mut repo=Repository::open(path,Durability::System).map_err(say)?;
    let mut store""",
)
storage = replace(
    storage,
    "let ok = accept(&result);",
    "let ok = accept(&result) && (!strict || result.gross_loss==0);",
)
storage = replace(
    storage,
    '"criterion": "net-positive-full-coverage-v1"',
    '"criterion": if strict {"positive-zero-gross-loss-v1"} else {"net-positive-full-coverage-v1"}',
)
(src / "foundation/store.rs").write_text(storage)
main = Path("examples/foundation/main.rs").read_text()
main = main[main.index("fn cycle(") :].replace(
    "knotrail_zero::foundation", "crate::foundation"
)
main = replace(
    main,
    '"step" => step(db)?,',
    """"step" => step(db)?,
        "protect" => foundation::protect(db)?,
        "export" => json!(foundation::restore(db,match args[3].as_str(){
            "c"=>foundation::Game::ConnectFour,"o"=>foundation::Game::Othello,_=>return Err("unknown game".into())})?),""",
)
(src / "main.rs").write_text(
    """mod knot;
mod foundation;
use std::io;
fn main()->Result<(),String>{ cycle(&std::env::args().collect::<Vec<_>>()) }
"""
    + main
)
with (src / "foundation.rs").open("a") as h:
    h.write(
        """pub fn protect(path:&std::path::Path)->Result<serde_json::Value,String>{
        store::acquire_mode(path,Authority{execution:true,discovery:true},true)
    }
"""
    )
(src / "knot.rs").write_text(
    "use knotrail::Pin;\n"
    + Path("src/knot/record.rs").read_text().split("pub fn body")[0].split("Pin};")[1]
)
lock = Path("foundation/two/Cargo.lock")
if lock.exists():
    shutil.copyfile(lock, out / "Cargo.lock")
subprocess.run(["rustfmt", "--edition", "2021", "src/main.rs"], cwd=out, check=True)
for cmd in ("build", "test"):
    subprocess.run(
        [
            "cargo",
            cmd,
            "--release",
            "-j1",
            *(["--locked"] if lock.exists() else []),
            *(["--workspace"] if cmd == "test" else []),
        ],
        cwd=out,
        check=True,
    )
