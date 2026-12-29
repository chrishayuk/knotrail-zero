"""Isolated optimiser sensitivity. Exactly the same data, network and epochs."""

import sys
import numpy as np
import torch
import represent_control as prior
from represent2_depth import root, lab
from represent_models import check
from privileged_data import digest, save
from represent2_scores import table
from represent2_small import fit as small_fit


def directory(i):
    return lab / f"block{i}" / "steps"


def run():
    check(root / "blocks.sha256")
    hashes = []
    for i in range(1, 9):
        d = directory(i)
        d.mkdir(exist_ok=True)
        seen = (d.parent / "examples.txt").read_text()
        save(d / "examples.txt", seen)
        seed = 307080 + i
        file = d / f"net-{seed}.npz"
        if not file.exists():
            small_fit(i, d, 64)
        hashes.append(f"{digest(file)}  {file}\n")
    save(root / "steps.sha256", "".join(hashes))


@torch.inference_mode()
def assess():
    from represent2_exam import config, populations

    config()
    check(root / "steps.sha256")
    cases = populations()
    rows = []
    records = []
    for cohort in ("held", "fresh"):
        panel = [(s, v) for s, v in cases[cohort] if len(set(v) - {"X"}) > 1]
        x = prior.inputs([s for s, v in panel])
        y = np.array([["XLDW".index(k) for k in v] for s, v in panel])
        best = y.max(1)
        for i in range(1, 9):
            for n in [64, 512]:
                prior.lab = directory(i) if n == 64 else directory(i).parent
                net = prior.load(307080 + i)
                z = torch.cat([net(b) for b in x.split(128)])
                r = torch.cat([net(b.flip(-1)).flip(-1) for b in x.split(128)])
                count = len((prior.lab / "examples.txt").read_text().splitlines())
                for share, q in enumerate([z, (z + r) * 0.5]):
                    a = q.masked_fill(x[:, 2].sum(1) == 0, -torch.inf).argmax(1).numpy()
                    ok = y[np.arange(len(y)), a] == best
                    rows.append(
                        [
                            cohort,
                            i,
                            n,
                            24 * ((count + n - 1) // n),
                            share,
                            len(y),
                            ok.sum(),
                            round(100 * ok.mean(), 5),
                        ]
                    )
                    records.append(
                        f"{cohort} {i} {n} {share} " + "".join(map(str, a)) + "\n"
                    )
    table("steps", "panel block batch updates share n optimal pct", rows)
    save(root / "step-actions.txt", "".join(records))


if __name__ == "__main__":
    for name in sys.argv[1:]:
        {"fit": run, "assess": assess}[name]()
