"""Assemble only existing learner bodies with a replacement for game.rs."""

from pathlib import Path
from hashlib import sha256
import subprocess

root = Path("search-study/iii")
dest = Path(globals().get("port_destination", "work/iii/port"))
dest.mkdir(exist_ok=True)
src = Path("src")
# The repository underwent a metadata rewrite. The Championship II tree
# is identical on both sides and remains reachable in a new tagged checkout.
frozen = "0492845cd4696db6a2bcee639f37778e4af8ee1d"
assert (
    subprocess.check_output(
        ["git", "rev-parse", "zero-championship-v2^{tree}"], text=True
    ).strip()
    == frozen
)


def write(name, s):
    (dest / (name + ".rs")).write_text(s)


for m in ["rng", "par", "dump", "model", "teach", "policy", "mcts", "selfplay"]:
    original = (src / f"{m}.rs").read_text()
    assert original.encode() == subprocess.check_output(
        ["git", "show", f"{frozen}:src/{m}.rs"]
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
for m in ["probes", "replication"]:
    write(m, (root / (m + ".rs")).read_text())
if __name__ == "__main__":
    write("main", (root / "crossgame.rs").read_text())
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "codegen-units=1",
            "-O",
            "main.rs",
            "-o",
            "play",
        ],
        cwd=dest,
        check=True,
    )
