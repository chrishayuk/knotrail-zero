"""Eight disjoint acquisition blocks. No model selection."""

from pathlib import Path
import sys
import subprocess
from privileged_data import save, key, digest, split, lab as prior
from represent2_audit import select
from represent2_fit import Arm, trial
from represent2_mine import run
from represent2_depth import root, lab
from represent2_scores import table
from represent_models import check

blocks = list(range(1, 9))


def groups():
    check(Path("results/represent/examples.sha256"))
    stream = (lab / "examples.txt").read_text().splitlines(True)
    train, _ = split()
    labels = dict(r.split() for r in (prior / "fit.txt").read_text().splitlines())
    groups = [[] for _ in range(9)]
    p = 0
    for seed, _, line in train:
        g, s, *_ = line.split()
        if len(set(labels[s]) - {"X"}) < 2:
            continue
        assert stream[p].split()[:2] == [g, s]
        idx, r = divmod(int(g), 112)
        if idx <= 8 and r < 32:
            groups[idx].append((seed, g, s, stream[p : p + 2]))
        p += 2
    assert p == len(stream)
    seen = set()
    records = []
    for j, rows in enumerate(groups):
        retain = [r for r in rows if key(r[2]) not in seen]
        keys = {key(r[2]) for r in retain}
        assert not keys & seen
        seen |= keys
        if j == 0:
            continue
        folder = lab / f"block{j}"
        folder.mkdir(exist_ok=True)
        path = folder / "examples.txt"
        save(path, "".join("".join(z) for _, _, _, z in retain))
        obs = {(seed, g): s for seed, g, s, _ in retain}
        run(f"block{j}", list(obs.values()))
        patterns = select(f"block{j}", len(obs))
        records.append(
            [
                j,
                112 * j,
                len(obs),
                len(rows),
                len(retain),
                len(keys),
                "/".join(f"{m:x}" for m in sorted(patterns)),
                digest(path),
            ]
        )
        for kind in ("raw", "spread"):
            run_name = f"block{j}/{kind}"
            spec = Arm(
                kind if patterns else "raw",
                data=f"block{j}/examples",
                seed=307070 + j,
                geometry=f"block{j}",
                n_games=len(obs),
            )
            if not (folder / f"{kind}.diag").is_file():
                trial(run_name, spec.command(run_name))
    table("blocks", "block start observed rows retained distinct masks hash", records)


def freeze():
    paths = []
    for j in blocks:
        folder = lab / f"block{j}"
        paths.extend(
            folder / k
            for k in (
                "examples.txt",
                "raw.diag",
                "spread.diag",
                f"net-{307080 + j}.npz",
            )
        )
    save(root / "blocks.sha256", "".join(f"{digest(p)}  {p}\n" for p in paths))


def assess(fresh):
    import numpy as np
    from represent2_scores import development
    from represent2_mine import exe

    if fresh:
        check(root / "players.sha256")
        panel = []
        for line in (lab / "outcomes.txt").read_text().splitlines():
            s, v = line.split()
            if len(set(v) - {"X"}) > 1:
                best = max(v, key="XLDW".index)
                panel.append((s, "".join(str(int(c == best)) for c in v)))
    else:
        panel = development()
    check(root / "blocks.sha256")
    seq = "".join(s + "\n" for s, _ in panel)
    masks = np.array([list(y) for _, y in panel]) == "1"
    result = []
    actions = []
    for j in blocks:
        folder = lab / f"block{j}"
        for kind in ["raw", "spread", "net"]:
            if kind == "net":
                cmd = [sys.executable, "neural/represent2_small.py", "play", str(j)]
            else:
                cmd = [exe, "play", str(folder / f"{kind}.diag"), "share"]
            moves = np.array(
                list(
                    map(int, subprocess.check_output(cmd, input=seq, text=True).split())
                )
            )
            assert len(moves) == len(panel)
            correct = masks[np.arange(len(moves)), moves].sum()
            actions.append(f"{j} {kind} " + "".join(map(str, moves)) + "\n")
            result.append(
                [j, kind, len(moves), correct, round(100 * correct / len(moves), 5)]
            )
    tag = "fresh" if fresh else "dev"
    table(f"blocks-{tag}", "block model decisions correct pct", result)
    save(root / f"block-actions-{tag}.txt", "".join(actions))


if __name__ == "__main__":
    for mode in sys.argv[1:]:
        if mode == "train":
            groups()
        elif mode == "freeze":
            freeze()
        else:
            assert mode in ["dev", "fresh"]
            assess(mode == "fresh")
