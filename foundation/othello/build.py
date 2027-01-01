"""Build the competitive profile using the public studies and Zero's existing MCTS."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess

here = Path(__file__).resolve().parent
root = here.parents[1]
dst = root / "work/othello"
dst.mkdir(parents=True, exist_ok=True)
frozen = json.loads((here.parent / "results/baseline.json").read_text())["othello"][
    "assets"
]


def read(study, name):
    return (root / "search-study" / study / "results" / name).read_text()


def verify(name, value):
    payload = (json.dumps(value, separators=(",", ":")) + "\n").encode()
    assert hashlib.sha256(payload).hexdigest() == frozen[name + ".json"]["sha256"], name
    return value


def profile(i):
    fit = json.loads(read("continuity", f"fit-{i}.json"))
    judge = json.loads(read("value", f"mixed-{i}.json"))
    return verify(
        f"direct{i}",
        dict(
            base=read("iv", f"{671104+i}/4-1.policy"),
            consumer="".join(
                row + "\n"
                for row in read("use", f"policy-{i}.txt").splitlines()
                if row.startswith("1 ")
            ),
            w=fit["w"],
            extra=fit["extra"],
            cuts=judge["cuts"],
            local=judge["packs"][0],
        ),
    )


def emit():
    profiles = [profile(i) for i in range(3)]
    leaf = verify("leaf", json.loads(read("twin", "leaf.txt")))
    table = json.loads(read("consume", "catalogs.json"))["0-chain-512"]
    verify(
        "graph",
        dict(
            table=table, terms=json.loads(read("consume", "depth-0.json"))["acquired"]
        ),
    )

    def const(name, ty, value):
        return f"const {name}:{ty}=" + json.dumps(value, allow_nan=False) + ";\n"

    data = const("W", "[f64;64]", leaf) + const("TABLE", "[[i32;10];8]", table)
    for name, key, ty in [
        ("BASE", "base", "&str"),
        ("CONSUMER", "consumer", "&str"),
        ("D_W", "w", "[f64;57]"),
        ("EXTRA", "extra", "[f64;31]"),
        ("CUTS", "cuts", "[f64;3]"),
        ("L_CUT", "cut", "f64"),
        ("L_RULES", "rules", "[[usize;7];24]"),
        ("L_BIAS", "bias", "[f64;15]"),
        ("L_W", "w", "[f64;24]"),
    ]:
        values = [(p["local"] if name.startswith("L_") else p)[key] for p in profiles]
        data += const(name, f"[{ty};3]", values)
    (dst / "constants.rs").write_text(data)


def build():
    emit()
    for p in here.glob("*.rs"):
        shutil.copyfile(p, dst / p.name)
    # Retain TWIN's two narrowly scoped search hooks without forking the generic
    # implementation or changing the historical source used by old builders.
    for module in ["rng", "dump", "policy", "model", "mcts"]:
        src = (root / "src" / (module + ".rs")).read_text()
        edits = {
            "policy": [("pub mod regions;", ""), ("pub mod specialists;", "")],
            "mcts": [
                (
                    "Leaf::Rollout | Leaf::Prior(_) => self.playout(state),",
                    "Leaf::Rollout | Leaf::Prior(_) => crate::blend(state,self.playout(state)),",
                ),
                (
                    "let guided = !matches!",
                    "let prior=crate::PICK.get(); let guided = (at==0 && prior < 64) || !matches!",
                ),
                (
                    "self.order(at);",
                    """if at==0 && prior<64 {
                let edges=&mut self.nodes[0].edges;
                let mass=0.45/edges.len() as f64;
                for e in edges {e.prior=mass+if e.mv==prior{0.55}else{0.};}
                }else{self.order(at);}""",
                ),
            ],
        }
        for before, after in edits.get(module, []):
            assert src.count(before) == 1, module
            src = src.replace(before, after)
        (dst / (module + ".rs")).write_text(src)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-Ccodegen-units=1",
            "-Cstrip=symbols",
            "main.rs",
            "-o",
            "zero-othello",
        ],
        cwd=dst,
        check=True,
    )


if __name__ == "__main__":
    build()
