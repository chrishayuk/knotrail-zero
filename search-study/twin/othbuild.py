"""Use only previous autonomous game records for the scalar leaf estimator."""

from shared import write, lab, here
from pathlib import Path
from games import replay
import numpy as np
import gzip
import subprocess
import shutil


def weights():
    data = []
    unique = set()
    for p in sorted(Path("search-study/address/results").glob("games-*.gz")):
        for line in gzip.open(p, "rt"):
            j, arm, seat, score, path = line.split()
            if int(arm) != 0 or path in unique:
                continue
            unique.add(path)
            path = [m if m < 64 else -1 for m in bytes.fromhex(path)]
            b, _ = replay(8, path)
            label = int(np.sign(sum(b.values())))
            assert label == (int(score) - 1) * (-1) ** int(seat)
            for t in range(26, len(path), 5):
                b, s = replay(8, path[:t])
                data.append(([s * b.get(i, 0) for i in range(64)], s * label))
    x, y = map(np.array, zip(*data))
    print("value fit", len(unique), len(y), flush=True)
    w = np.linalg.solve(x.T @ x + 256 * np.eye(64), x.T @ y)
    text = "[" + ",".join(f"{v:.12f}" for v in w) + "]"
    write("leaf.txt", text + "\n")
    return text


def build():
    folder = lab / "othello"
    folder.mkdir(exist_ok=True)
    source = Path("work/address/port")
    for name in ["dump", "game", "model", "policy", "rng"]:
        shutil.copy(source / f"{name}.rs", folder)
    src = (source / "mcts.rs").read_text()

    def replace(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    replace(
        "Leaf::Rollout | Leaf::Prior(_) => self.playout(state),",
        "Leaf::Rollout | Leaf::Prior(_) => crate::blend(state,self.playout(state)),",
    )
    replace(
        "let guided = !matches!",
        "let prior=crate::PICK.get(); let guided = (at==0 && prior < 64) || !matches!",
    )
    replace(
        "self.order(at);",
        "if at==0 && prior<64 {let edges=&mut self.nodes[0].edges;let mass=0.45/edges.len() as f64; for e in edges{e.prior=mass+if e.mv==prior{0.55}else{0.};}}else{self.order(at);}",
    )
    (folder / "mcts.rs").write_text(src)
    (folder / "main.rs").write_text(
        (here / "othello.rs").read_text() + "\nconst W:[f64;64]=" + weights() + ";\n"
    )
    subprocess.run(
        [
            "rustc",
            "-O",
            "--edition=2021",
            "-C",
            "codegen-units=1",
            folder / "main.rs",
            "-o",
            lab / "ot",
        ],
        check=True,
    )


if __name__ == "__main__":
    build()
