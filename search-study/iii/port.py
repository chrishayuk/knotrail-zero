"""Assemble only existing learner bodies with a replacement for game.rs."""

from pathlib import Path
from hashlib import sha256
import subprocess

root = Path("search-study/iii")
dest = Path("work/iii/port")
dest.mkdir(exist_ok=True)
src = Path("src")


def write(name, s):
    (dest / (name + ".rs")).write_text(s)


for m in ["rng", "par", "dump", "model", "teach", "policy", "mcts", "selfplay"]:
    original = (src / f"{m}.rs").read_text()
    assert original.encode() == subprocess.check_output(
        ["git", "show", f"61b2781:src/{m}.rs"]
    )
    text = "".join(
        line
        for line in original.splitlines(keepends=True)
        if not line.startswith("pub mod ")
    )
    print(
        m,
        sha256(original.encode()).hexdigest(),
        len(original) - len(text),
        "declaration bytes omitted",
    )
    write(m, text)
kind = (
    (src / "arena.rs")
    .read_text()
    .split("pub enum Kind")[1]
    .split("#[derive(Clone)]")[0]
)
write(
    "arena",
    "use crate::mcts::Leaf;use crate::model::Compiled;use crate::policy::CompiledPolicy;\n#[derive(Clone, Copy, Debug, PartialEq)]\npub enum Kind"
    + kind,
)
game = (
    (src / "game.rs")
    .read_text()
    .split("pub const TTT")[0]
    .replace("MOST: usize = 15", "MOST: usize = 64")
)
rules = (
    (root / "othello.rs").read_text().split("const WEST:")[1].split("fn generate(")[0]
)
write("game", game + "const WEST:" + rules + (root / "adapter.rs").read_text())
driver = (root / "crossgame.rs").read_text()
if (root / "probes.rs").exists():
    write("probes", (root / "probes.rs").read_text())
    driver = driver.replace(
        "fn main() {",
        """mod probes;
fn main() {
    match std::env::args().nth(1).as_deref(){
        Some("sample")=>return probes::sample(),
        Some("ties")=>return probes::games(),
        _=>{}
    }""",
    )
write("main", driver)
subprocess.run(
    ["rustc", "--edition=2021", "-C", "codegen-units=1", "-O", "main.rs", "-o", "play"],
    cwd=dest,
    check=True,
)
