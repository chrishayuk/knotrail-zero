"""Assemble an allowlisted offline reproduction. Never upload anything."""

from pathlib import Path
import hashlib
import csv
import zipfile

out = Path("work/iii/zero-discovery")
source = Path("search-study/iii/kit")
out.mkdir(parents=True, exist_ok=True)
names = []


def write(name, content):
    assert "/" not in name
    (out / name).write_text(content)
    names.append(name)


def read(path):
    return Path(path).read_text()


for name in ["README.md", "replay.py"]:
    write(name, read(source / name))
write("discover.rs", read("examples/discover.rs"))
write("game.rs", read("src/game.rs"))
write("rng.rs", read("src/rng.rs"))
write("filter.rules", read("results/championship2/filter.rules"))
write(
    "observe.rs",
    read("examples/relations/observe.rs")
    .split("#[cfg(test)]")[0]
    .replace("use knotrail_zero::", "use crate::"),
)
write(
    "miner.rs",
    "pub fn cells"
    + read("examples/relations/miner.rs")
    .split("pub fn cells")[1]
    .split("fn subsets(")[0],
)
write(
    "rules.rs",
    "use crate::{miner::cells,observe::{Layout, View},game::State};\nuse std::fs;\npub struct Rules"
    + read("examples/relations/rules.rs")
    .split("pub struct Rules")[1]
    .split("pub fn discover")[0],
)
# Drop the private scorer, file-based evaluation and all competition adapters.
s = read("examples/discover_chain.rs")
chain = (
    """#![allow(dead_code)]
mod game;
mod rng;
mod miner;
mod rules;
mod observe;
use game::{State,C4};
use std::io::{self,BufRead};

fn board"""
    + s.split("fn board")[1].split("fn main()")[0]
    + """
fn main(){
    let shapes:Vec<_>=std::env::args().nth(1).unwrap().split('/').map(|p|u64::from_str_radix(p,16).unwrap()).collect();
    let layout=observe::Layout::new("spread",&shapes);
    fit(&layout,&rules::Rules::load("filter.rules"));
}
"""
)
write("chain.rs", chain.replace("use std::array::from_fn;\n", ""))
s = read("examples/relations_horizon.rs")
write(
    "experience.rs",
    "#![allow(dead_code)]\nmod game;\n"
    + s[s.index("use knotrail_zero") :]
    .replace("use knotrail_zero::", "use game::")
    .replace("use game::game::", "use game::"),
)
for name in ["episodes", "geometry-0", "fitted"]:
    write(
        name + ".csv",
        "\n".join(
            x
            for x in read("results/discover/" + name + ".csv").splitlines()
            if not x.startswith("308005,")
        )
        + "\n",
    )
for row in csv.DictReader(read(out / "episodes.csv").splitlines()):
    seed = row["seed"]
    log = read("work/discover/" + seed + ".games")
    write(seed + ".games", log)
    lines = log.splitlines()
    evidence = read("work/discover/" + seed + ".train")
    assert hashlib.sha256(evidence.encode()).hexdigest() == row["evidence_sha256"]
    selected = [0] * len(lines)
    for item in evidence.splitlines():
        index, s, _ = item.split()
        assert lines[int(index)].startswith(s)
        selected[int(index)] |= 1 << len(s)
    write(seed + ".selection", "".join(f"{i:x}\n" for i in selected))
assert set(x.name for x in out.iterdir()) <= set(names + ["SHA256SUMS"])
write(
    "SHA256SUMS",
    "".join(
        hashlib.sha256((out / name).read_bytes()).hexdigest() + "  " + name + "\n"
        for name in sorted(names)
    ),
)
with zipfile.ZipFile(out.with_suffix(".zip"), "w") as z:
    for name in sorted(names):
        info = zipfile.ZipInfo("zero-discovery/" + name, (2026, 12, 29, 0, 0, 0))
        z.writestr(info, (out / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
print(
    len(names),
    "files",
    hashlib.sha256(out.with_suffix(".zip").read_bytes()).hexdigest(),
)
