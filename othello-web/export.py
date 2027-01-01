"""One-way export from archived findings. Run in the research checkout only."""

from pathlib import Path
import json
import re
import subprocess

s = Path("search-study")
p = Path("othello-web")
src = p / "src"


def data(study, name):
    return (s / study / "results" / name).read_text()


def save(path, obj):
    (p / "v1/models" / (path + ".json")).write_text(
        json.dumps(obj, separators=(",", ":")) + "\n"
    )


for k in range(3):
    a = json.loads(data("continuity", f"fit-{k}.json"))
    b = json.loads(data("value", f"mixed-{k}.json"))
    assert all(row[0] == 0 for row in b["packs"][0]["rules"])
    save(
        f"direct{k}",
        dict(
            base=data("iv", f"{671104 + k}/4-1.policy"),
            consumer="".join(
                r + "\n"
                for r in data("use", f"policy-{k}.txt").splitlines()
                if r.startswith("1 ")
            ),
            w=a["w"],
            extra=a["extra"],
            cuts=b["cuts"],
            local=b["packs"][0],
        ),
    )
save("leaf", json.loads(data("twin", "leaf.txt")))
save("early", data("iv", "671104/1-1.policy"))
save(
    "persistence",
    dict(
        program=data("iv", "channels/0.program"),
        weights=list(
            map(float, data("iv", "channels/0.weights").splitlines()[5].split()[3:])
        ),
    ),
)
save(
    "graph",
    dict(
        table=json.loads(data("consume", "catalogs.json"))["0-chain-512"],
        terms=json.loads(data("consume", "depth-0.json"))["acquired"],
    ),
)
# Snapshot the frozen Rust executors. Keep CLI, clocks and training outside.
for name in ["game", "policy", "model", "dump", "mcts", "rng"]:
    t = Path(f"work/twin/othello/{name}.rs").read_text().split("#[cfg(test)]")[0]
    if name == "game":
        t = t.replace("v & v.wrapping_neg()", "v.isolate_lowest_one()")
        t = (
            "//! Frozen 8 by 8 Othello adapter. Bit zero is A1.\n"
            + t[t.index("pub const EMPTY:") :]
        )
    (src / f"{name}.rs").write_text(t.rstrip() + "\n")
t = Path("work/address/port/channels.rs").read_text()


def between(x, y):
    return t[t.index(x) : t.index(y, t.index(x))]


a = between("type Weights", "fn loss(")
a = re.sub("let text =.*?unwrap\\(\\);", "let text = PROGRAM;", a, count=1, flags=re.S)
a = a.replace("fn read(k: usize)", "fn read()")
a += between("struct Term {", "pub fn play(")
a += between("fn policy_terms(", "// Action scores")
a = a.replace(
    'fs::read_to_string(format!("search-study/use/results/policy-{k}.txt"))\n        .unwrap()',
    "CONSUMER[k]",
)
a += between("const NMAP:", "pub fn maps()")
a = re.sub(
    r'&fs::read_to_string\(format!\("search-study/iv/results/\{\}/4-1.policy", 671104 \+ i\)\)\s*.unwrap\(\)',
    "BASE[i]",
    a,
)
assert "fs::" not in a
(src / "channels.rs").write_text(a)
t = (s / "consume/observer.rs").read_text()
(src / "observer.rs").write_text(t[t.index("fn offset(") :])
t = (s / "consume/relations.rs").read_text()
(src / "relations.rs").write_text(
    t[t.index("pub type Rule") : t.index("pub fn learn")].rstrip() + "\n"
)
t = (s / "twin/othello.rs").read_text()
(src / "blend.rs").write_text(between("thread_local!", "fn cpu()"))

subprocess.run(
    [
        "rustfmt",
        "--edition",
        "2021",
        "--config",
        "skip_children=true",
        *sorted(src.glob("*.rs")),
    ],
    check=True,
)
